import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("cloudstream")

ADB_TARGET = os.getenv("ADB_TARGET", "localhost:5555")
STREAM_WIDTH = int(os.getenv("STREAM_WIDTH", "1280"))
STREAM_HEIGHT = int(os.getenv("STREAM_HEIGHT", "720"))
STREAM_BITRATE = os.getenv("STREAM_BITRATE", "2000000")
STREAM_FPS = int(os.getenv("STREAM_FPS", "30"))

KEY_MAP = {
    "up": 19,
    "down": 20,
    "left": 21,
    "right": 22,
    "enter": 23,
    "back": 4,
    "play": 85,
    "pause": 85,
    "rewind": 89,
    "fastforward": 90,
    "options": 82,
    "replay": 88,
    "home": 3,
}


async def wait_for_adb(max_retries: int = 60):
    for attempt in range(1, max_retries + 1):
        proc = await asyncio.create_subprocess_exec(
            "adb", "connect", ADB_TARGET,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        output = stdout.decode().strip()
        if "connected" in output.lower():
            logger.info("ADB connected to %s", ADB_TARGET)
            return
        logger.warning("ADB attempt %d/%d: %s", attempt, max_retries, output)
        await asyncio.sleep(2)
    raise RuntimeError(f"ADB connection to {ADB_TARGET} failed after {max_retries} attempts")


async def wait_for_boot():
    logger.info("Waiting for Android boot...")
    for _ in range(60):
        proc = await asyncio.create_subprocess_exec(
            "adb", "-s", ADB_TARGET, "shell", "getprop", "sys.boot_completed",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await proc.communicate()
        if stdout.decode().strip() == "1":
            logger.info("Android boot complete.")
            return
        await asyncio.sleep(2)
    logger.warning("Boot wait timed out — proceeding anyway.")


async def setup_android():
    cmds = [
        ["adb", "-s", ADB_TARGET, "shell", "svc", "power", "stayon", "true"],
        ["adb", "-s", ADB_TARGET, "shell", "settings", "put", "system", "screen_off_timeout", "2147483647"],
    ]
    apk_path = os.getenv("APK_PATH", "")
    if apk_path and os.path.isfile(apk_path):
        logger.info("Installing APK: %s", apk_path)
        cmds.append(["adb", "-s", ADB_TARGET, "install", "-r", "-g", apk_path])

    for cmd in cmds:
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        await asyncio.wait_for(proc.communicate(), timeout=120)


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    logger.info("CloudStream IPTV Server starting...")
    await wait_for_adb()
    await wait_for_boot()
    await setup_android()
    logger.info("Server ready — accepting requests.")
    yield
    logger.info("Server shutting down.")


app = FastAPI(title="CloudStream IPTV Server", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    proc = await asyncio.create_subprocess_exec(
        "adb", "-s", ADB_TARGET, "shell", "echo", "ok",
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
        adb_ok = "ok" in stdout.decode()
    except asyncio.TimeoutError:
        adb_ok = False
    return {"status": "healthy" if adb_ok else "degraded", "adb_connected": adb_ok}


@app.get("/control")
async def control(button: str = Query(...)):
    key = button.lower().strip()
    if key not in KEY_MAP:
        raise HTTPException(400, f"Unknown button '{button}'. Valid: {list(KEY_MAP.keys())}")

    keycode = KEY_MAP[key]
    logger.info("CONTROL  %s -> keycode %d", key, keycode)

    proc = await asyncio.create_subprocess_exec(
        "adb", "-s", ADB_TARGET, "shell", "input", "keyevent", str(keycode),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(proc.communicate(), timeout=5)
        if proc.returncode != 0:
            logger.error("ADB keyevent error: %s", stderr.decode())
            return JSONResponse({"status": "error", "detail": "ADB failed"}, 502)
    except asyncio.TimeoutError:
        proc.kill()
        return JSONResponse({"status": "error", "detail": "ADB timeout"}, 504)

    return {"status": "ok", "button": key, "keycode": keycode}


async def stream_generator():
    """screenrecord H.264 -> FFmpeg MPEG-TS pipeline with auto-restart loop."""
    logger.info("Starting video pipeline...")

    # Shell loop restarts screenrecord every 3 min (Android hard limit)
    capture_cmd = (
        f"while true; do "
        f"adb -s {ADB_TARGET} exec-out screenrecord "
        f"--output-format=h264 "
        f"--size={STREAM_WIDTH}x{STREAM_HEIGHT} "
        f"--bit-rate={STREAM_BITRATE} -; "
        f"sleep 0.1; done"
    )

    ffmpeg_cmd = [
        "ffmpeg",
        "-fflags", "nobuffer",
        "-flags", "low_delay",
        "-probesize", "32",
        "-analyzeduration", "0",
        "-f", "h264",
        "-i", "pipe:0",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "zerolatency",
        "-b:v", "1500k",
        "-maxrate", "1500k",
        "-bufsize", "3000k",
        "-g", str(STREAM_FPS),
        "-r", str(STREAM_FPS),
        "-f", "mpegts",
        "-flush_packets", "1",
        "pipe:1",
    ]

    p_capture = None
    p_ffmpeg = None

    try:
        p_capture = await asyncio.create_subprocess_shell(
            capture_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        p_ffmpeg = await asyncio.create_subprocess_exec(
            *ffmpeg_cmd,
            stdin=p_capture.stdout,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        logger.info("Pipeline active: screenrecord -> ffmpeg -> HTTP")

        while True:
            chunk = await p_ffmpeg.stdout.read(65536)
            if not chunk:
                break
            yield chunk

    except asyncio.CancelledError:
        logger.info("Client disconnected — tearing down pipeline.")
    except Exception as e:
        logger.error("Pipeline error: %s", e)
    finally:
        for proc in [p_ffmpeg, p_capture]:
            if proc and proc.returncode is None:
                try:
                    proc.kill()
                    await asyncio.wait_for(proc.wait(), timeout=5)
                except Exception:
                    pass
        logger.info("Pipeline cleaned up.")


@app.get("/stream.ts")
async def get_stream():
    return StreamingResponse(
        stream_generator(),
        media_type="video/mp2t",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Connection": "keep-alive",
            "X-Content-Type-Options": "nosniff",
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080, timeout_keep_alive=0, log_level="info")
