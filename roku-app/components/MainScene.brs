sub init()
    m.video = m.top.findNode("mainVideo")
    m.statusBg = m.top.findNode("statusBg")
    m.statusLabel = m.top.findNode("statusLabel")

    m.streamUrl = m.global.streamUrl
    m.controlUrl = m.global.controlUrl

    m.reconnectAttempt = 0

    m.reconnectTimer = CreateObject("roSGNode", "Timer")
    m.reconnectTimer.repeat = false
    m.reconnectTimer.observeField("fire", "onReconnect")

    startVideo()
end sub


sub startVideo()
    content = CreateObject("roSGNode", "ContentNode")
    content.url = m.streamUrl
    content.streamFormat = "ts"
    content.live = true

    m.video.content = content
    m.video.control = "play"
    m.video.observeField("state", "onVideoStateChange")

    showStatus("Conectando...")
end sub


sub onVideoStateChange()
    state = m.video.state

    if state = "playing"
        m.reconnectAttempt = 0
        hideStatus()

    else if state = "buffering" or state = "loading"
        showStatus("Carregando...")

    else if state = "error" or state = "finished"
        m.reconnectAttempt = m.reconnectAttempt + 1
        delay = getBackoffDelay(m.reconnectAttempt)
        showStatus("Reconectando em " + str(delay).trim() + "s...")
        m.reconnectTimer.duration = delay
        m.reconnectTimer.control = "start"
    end if
end sub


function getBackoffDelay(attempt as Integer) as Integer
    delay = 2
    for i = 1 to attempt - 1
        delay = delay * 2
        if delay > 30
            delay = 30
            exit for
        end if
    end for
    return delay
end function


sub onReconnect()
    showStatus("Reconectando...")
    m.video.control = "stop"
    startVideo()
end sub


sub showStatus(text as String)
    m.statusLabel.text = text
    m.statusBg.visible = true
end sub


sub hideStatus()
    m.statusBg.visible = false
end sub


function onKeyEvent(key as String, press as Boolean) as Boolean
    if not press then return false

    command = ""

    if key = "up"
        command = "up"
    else if key = "down"
        command = "down"
    else if key = "left"
        command = "left"
    else if key = "right"
        command = "right"
    else if key = "OK"
        command = "enter"
    else if key = "back"
        command = "back"
    else if key = "play"
        command = "play"
    else if key = "pause"
        command = "pause"
    else if key = "rewind" or key = "rev"
        command = "rewind"
    else if key = "fastforward" or key = "fwd"
        command = "fastforward"
    else if key = "options"
        command = "options"
    else if key = "replay"
        command = "replay"
    end if

    if command <> ""
        sendRemoteCommand(command)
        return true
    end if

    return false
end function


sub sendRemoteCommand(cmd as String)
    ' New Task per command — avoids the "RUN ignored while already running" race
    url = m.controlUrl + "?button=" + cmd
    task = CreateObject("roSGNode", "ControlTask")
    task.requestUrl = url
    task.control = "RUN"
end sub
