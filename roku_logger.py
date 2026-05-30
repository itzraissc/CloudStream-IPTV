import socket
import sys
import threading
import time

def listen_to_roku(ip, port=8085):
    print(f"[*] Tentando conectar ao log do Roku em {ip}:{port}...")
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(10)
        s.connect((ip, port))
        print("[+] Conectado ao log do Roku.")
        s.settimeout(None)
        
        while True:
            data = s.recv(4096)
            if not data:
                break
            print(data.decode(errors='ignore'), end='', flush=True)
    except Exception as e:
        print(f"[!] Erro de conexão: {e}")
    finally:
        print("[*] Conexão encerrada.")

if __name__ == "__main__":
    roku_ip = "192.168.1.160"
    listen_to_roku(roku_ip)
