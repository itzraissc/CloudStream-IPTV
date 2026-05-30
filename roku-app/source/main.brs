sub Main(args as Object)
    screen = CreateObject("roSGScreen")
    port = CreateObject("roMessagePort")
    screen.setMessagePort(port)

    ' ============================================================
    '  CONFIGURACAO: Substitua pelas suas URLs reais do Ngrok
    ' ============================================================
    globalNode = screen.getGlobalNode()
    globalNode.addFields({
        streamUrl: "https://c020-138-122-204-162.ngrok-free.app/stream.ts"
        controlUrl: "https://3361-138-122-204-162.ngrok-free.app/control"
    })

    scene = screen.CreateScene("MainScene")
    screen.show()

    while true
        msg = wait(0, port)
        if type(msg) = "roSGScreenEvent"
            if msg.isScreenClosed() then return
        end if
    end while
end sub
