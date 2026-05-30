# CloudStream IPTV - Nuvem Privada Roku 🚀

Este sistema permite que você faça streaming de um Android (IPTV / UniTV) rodando no seu PC local direto para qualquer TV Roku no mundo, com latência ultra-baixa e controle remoto funcional.

## 🏗️ Estrutura do Projeto
- **/server**: Docker Compose com Redroid (Android 11) + Servidor Python de Controle e Stream.
- **/roku-app**: Aplicativo nativo em BrightScript para instalar na sua TV.
- `build.ps1`: Script automatizado para compilar e enviar o app para a TV na sua rede local.

## 🛠️ Como instalar em outra casa (Internet diferente)

### 1. No seu PC "Servidor" (Onde o Android roda):
- Mantenha o **Docker** e o **Ngrok** rodando.
- O Ngrok gera links públicos (HTTPS). Se você desligar e ligar o Ngrok, os links mudam (a menos que tenha uma conta paga).

### 2. Na TV da outra casa:
- Coloque a TV em **Developer Mode** (comando no controle: `Home x3, Cima x2, Direita, Esquerda, Direita, Esquerda, Direita`).
- Pegue o arquivo `cloudstream.zip` deste repositório.
- Acesse o IP da TV pelo navegador (ex: `http://192.168.1.50`) e faça o upload do arquivo ZIP.
- **Dica:** Antes de gerar o ZIP, lembre-se de atualizar as URLs do Ngrok no arquivo `source/main.brs`.

## 🎮 Comandos do Controle
Setas, OK e Back funcionam como o controle original do Android. Play/Pause e atalhos de mídia também estão mapeados.

---
*Desenvolvido por Antigravity Senior Engineer.*
