param(
    [string]$TargetHost = "localhost"
)

$ErrorActionPreference = "Stop"

function Assert-Match {
    param([string]$Label, [string]$Text, [string]$Pattern)
    if ($Text -notmatch $Pattern) {
        Write-Error "[FAIL] $Label (pattern '$Pattern' tidak ditemukan)"
    }
    Write-Host "[PASS] $Label" -ForegroundColor Green
}

Write-Host "Menguji Apache Reverse Proxy (HTTP 80 & HTTPS 443) + Backend Terisolasi pada $TargetHost ..." -ForegroundColor Cyan

# 1. Uji HTTP GET (Port 80 - tanpa redirect)
$httpGet = curl.exe -sS -i "http://${TargetHost}/"
Assert-Match "HTTP GET / (200 OK, tanpa redirect ke 443)" $httpGet "HTTP/1\.\d 200"

# 2. Uji HTTPS GET (Port 443 - TLS/OpenSSL)
$httpsGet = curl.exe -skS -i "https://${TargetHost}/"
Assert-Match "HTTPS GET / (200 OK)" $httpsGet "HTTP/1\.\d 200"

# 3. Uji Header Reverse Proxy via /api/info
$apiHttp = curl.exe -sS "http://${TargetHost}/api/info"
Assert-Match "Reverse Proxy header X-Forwarded-For terdeteksi" $apiHttp '"x_forwarded_for":\s*"(?!\(tidak ada\))'
Assert-Match "Reverse Proxy header X-Real-IP terdeteksi" $apiHttp '"x_real_ip":\s*"(?!\(tidak ada\))'
Assert-Match "Protokol HTTP terdeteksi di backend" $apiHttp '"protocol":\s*"http"'

$apiHttps = curl.exe -skS "https://${TargetHost}/api/info"
Assert-Match "Protokol HTTPS terdeteksi di backend" $apiHttps '"protocol":\s*"https"'

# 4. Uji HTTP POST /login (Port 80)
$httpPost = curl.exe -sS -X POST -d "username=uji_http&password=rahasia80" "http://${TargetHost}/login"
Assert-Match "HTTP POST /login (Port 80)" $httpPost "Port: 80"
Assert-Match "HTTP POST payload diterima backend" $httpPost "username=uji_http&amp;password=rahasia80"

# 5. Uji HTTPS POST /login (Port 443)
$httpsPost = curl.exe -skS -X POST -d "username=uji_https&password=rahasia443" "https://${TargetHost}/login"
Assert-Match "HTTPS POST /login (Port 443)" $httpsPost "Port: 443"
Assert-Match "HTTPS POST payload diterima backend" $httpsPost "username=uji_https&amp;password=rahasia443"

# 6. Uji Sertifikat OpenSSL & Isolasi Backend (jika dijalankan lokal di host server)
if ($TargetHost -eq "localhost" -or $TargetHost -eq "127.0.0.1") {
    $certInfo = docker exec apache-reverse-proxy openssl x509 -in /usr/local/apache2/conf/ssl/server.crt -noout -subject -issuer -dates
    Assert-Match "Sertifikat OpenSSL aktif di container proxy" ($certInfo -join "`n") "subject="
    Write-Host "`nDetail Sertifikat OpenSSL:" -ForegroundColor Cyan
    Write-Host ($certInfo -join "`n") -ForegroundColor Gray
}

Write-Host "`nSemua pengujian lulus. Siap untuk demo Nmap, Wireshark, dan Tailscale!" -ForegroundColor Green
