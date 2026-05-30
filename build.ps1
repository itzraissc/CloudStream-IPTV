$sourceDir = "C:\Users\itzra\Documents\Dev\APP ROKU 2\roku-app"
$zipPath = "C:\Users\itzra\Documents\Dev\APP ROKU 2\cloudstream.zip"
$rokuIp = "192.168.1.160" # IP do Roku TV na sua rede LOCAL
$rokuUser = "rokudev"
$rokuPass = "12345"

Write-Host "[*] Iniciando Build: CloudStream IPTV" -ForegroundColor Cyan

# 1. Limpeza
if (Test-Path $zipPath) { Remove-Item $zipPath -Force }

# 2. Compactação (Garante compatibilidade de charset e caminho)
Push-Location $sourceDir
tar.exe -a -c -f $zipPath *
Pop-Location

if (-not (Test-Path $zipPath)) {
    Write-Host "[!] Erro: Falha ao criar arquivo ZIP." -ForegroundColor Red
    exit 1
}

# 3. Deploy via ECP API
Write-Host "[*] Instalando no Roku em $rokuIp..." -ForegroundColor Yellow

$auth = [System.Convert]::ToBase64String([System.Text.Encoding]::ASCII.GetBytes("${rokuUser}:${rokuPass}"))
$headers = @{ "Authorization" = "Basic $auth" }

try {
    # O Roku espera um formulário multipart/form-data
    $upload = curl.exe -v --anyauth -u "${rokuUser}:${rokuPass}" `
              -F "mysubmit=Install" `
              -F "archive=@$zipPath" `
              -F "passwd=" `
              "http://${rokuIp}/plugin_install" 2>&1

    if ($upload -match "Success" -or $upload -match "Install Success") {
        Write-Host "[+] APP INSTALADO COM SUCESSO!" -ForegroundColor Green
    } else {
        Write-Host "[!] Falha no Deploy. Verifique se o Developer Mode está ativo." -ForegroundColor Red
        $upload | Select-Object -First 10
    }
} catch {
    Write-Host "[!!] Erro crítico na conexão: $_" -ForegroundColor Red
}

Write-Host "[*] Processo finalizado."
