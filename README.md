# Demo Praktikum Jaringan Komputer: Apache Reverse Proxy + HTTPS (OpenSSL)

Proyek Docker Compose ini mendemonstrasikan arsitektur **Reverse Proxy (Apache HTTP Server)** dengan dukungan **HTTP (port 80)** dan **HTTPS/TLS (port 443)** secara bersamaan tanpa redirect otomatis, serta sebuah **Backend Service terisolasi** di jaringan internal Docker — lengkap dengan **form POST dummy** untuk capture Wireshark, skrip **self-check otomatis**, dan **panduan demo tim**.

## Arsitektur

```text
                       Host / Tailscale Network
                      (Hanya Port 80 & 443 terbuka)
                                   │
                    ┌──────────────┴──────────────┐
                    ▼                             ▼
             HTTP (Port 80)               HTTPS (Port 443)
          [Plaintext / No Redirect]      [TLS / OpenSSL]
                    └──────────────┬──────────────┘
                                   ▼
                 ┌───────────────────────────────────┐
                 │  Container: apache-reverse-proxy  │
                 │  (httpd:alpine + mod_proxy + ssl) │
                 └─────────────────┬─────────────────┘
                                   │  Docker Internal Bridge (internal_net)
                                   │  ProxyPass -> http://backend:5000/
                                   ▼
                 ┌───────────────────────────────────┐
                 │    Container: isolated-backend    │
                 │  (Python HTTP Server :5000)       │
                 │  TIDAK diekspos ke Host!          │
                 └───────────────────────────────────┘
```

## Struktur Direktori

```text
.
├── docker-compose.yml          # Orkestrasi container proxy & backend terisolasi
├── test_demo.ps1               # Skrip self-check otomatis (HTTP, HTTPS, POST, header proxy, SSL)
├── PANDUAN_DEMO_TIM.md         # Panduan operasional demo tim, Tailscale, troubleshooting & Q&A
├── README.md                   # Dokumentasi ringkas & cheat-sheet perintah
├── certs/                      # Lokasi output sertifikat OpenSSL (server.crt & server.key)
├── proxy/
│   ├── Dockerfile              # Image httpd:alpine + OpenSSL + modul proxy, ssl & headers
│   ├── entrypoint.sh           # Script auto-generate self-signed certificate RSA 2048-bit
│   └── conf/
│       └── reverse-proxy.conf  # Konfigurasi VirtualHost 80 (HTTP) & 443 (HTTPS) tanpa redirect
└── backend/
    ├── Dockerfile              # Image python:3.12-alpine (ringan, tanpa dependensi eksternal)
    └── app.py                  # Halaman identitas kelompok, tabel header proxy, & form POST /login
```

> **Kustomisasi Identitas Kelompok:** Ubah nilai `GROUP_NAME` di `docker-compose.yml` (default: `Demo Reverse Proxy & HTTPS - Kelompok X`).

---

## 1. Menjalankan & Mematikan Server

### Menjalankan server (build & start di background)
```bash
docker compose up -d --build
```
Saat pertama kali dijalankan, `proxy/entrypoint.sh` akan otomatis men-generate self-signed certificate (`certs/server.crt` dan `certs/server.key`) menggunakan OpenSSL jika file sertifikat belum ada.

### Self-check otomatis (PowerShell)
```powershell
.\test_demo.ps1
```
Untuk uji jarak jauh ke IP Tailscale server (`100.x.y.z`):
```powershell
.\test_demo.ps1 -TargetHost 100.x.y.z
```

### Melihat status & log container
```bash
docker compose ps
docker compose logs -f
```

### Mematikan server (wajib setelah selesai demo)
```bash
docker compose down
```

---

## 2. Cek & Generate Ulang Sertifikat OpenSSL

### Melihat detail sertifikat aktif di container
```bash
docker exec apache-reverse-proxy openssl x509 -in /usr/local/apache2/conf/ssl/server.crt -noout -subject -issuer -dates
```

### Generate ulang sertifikat langsung di tempat (dengan IP Server / IP Tailscale)
Ganti `<IP_SERVER>` dengan IP LAN atau IP Tailscale server:
```bash
docker exec apache-reverse-proxy openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /usr/local/apache2/conf/ssl/server.key \
  -out /usr/local/apache2/conf/ssl/server.crt \
  -subj "/C=ID/ST=Jawa Timur/L=Surabaya/O=Praktikum Jarkomlan/OU=Reverse Proxy Demo/CN=<IP_SERVER>" \
  -addext "subjectAltName=IP:<IP_SERVER>,DNS:localhost"
docker restart apache-reverse-proxy
```

---

## 3. Verifikasi Lokal (`curl`)

### Uji akses HTTP (Port 80 — Plaintext, tanpa redirect)
```bash
curl -i http://localhost/
```

### Uji akses HTTPS (Port 443 — TLS Terenkripsi)
Gunakan flag `-k` (`--insecure`) karena sertifikat bersifat *self-signed*:
```bash
curl -k -i https://localhost/
```

### Uji POST Form (simulasi kirim kredensial dummy lewat Reverse Proxy)
```bash
curl -s -X POST -d "username=admin_demo&password=rahasia123" http://localhost/login
curl -k -s -X POST -d "username=admin_demo&password=rahasia123" https://localhost/login
```

### Cek header Reverse Proxy dalam format JSON (`/api/info`)
```bash
curl -s http://localhost/api/info
curl -k -s https://localhost/api/info
```

---

## 4. Verifikasi Isolasi Backend via Nmap (IP Tailscale)

Dari perangkat lain di jaringan Tailscale yang sama (cek IP server dengan `tailscale ip -4`), ganti `<IP_TAILSCALE>` dengan IP server (misal `100.x.y.z`):

```bash
nmap -sV -p 80,443,5000 <IP_TAILSCALE>
```

**Hasil yang diharapkan:**
- `80/tcp   open            http      Apache httpd`
- `443/tcp  open            ssl/http  Apache httpd`
- `5000/tcp closed/filtered` *(membuktikan backend terisolasi di jaringan internal Docker dan tidak terekspos ke luar)*.

---

## 5. Perbandingan Paket HTTP vs HTTPS di Wireshark

1. Buka **Wireshark** di Client, pilih interface jaringan yang sesuai (`Tailscale`, `Ethernet`/`Wi-Fi`, atau `Npcap Loopback Adapter` untuk pengujian lokal).
2. Gunakan display filter berikut:

| Tujuan | Display Filter Wireshark |
| :--- | :--- |
| Bandingkan port 80 & 443 sekaligus | `tcp.port == 80 \|\| tcp.port == 443` |
| Hanya trafik HTTP (plaintext) | `http` |
| Hanya trafik HTTPS (TLS terenkripsi) | `tls && tcp.port == 443` |
| Filter spesifik ke IP server Tailscale | `ip.addr == <IP_TAILSCALE> && (http \|\| tls)` |

### Skenario Demo di Wireshark:
- **HTTP (Port 80):**
  1. Buka `http://<IP_TAILSCALE>/`, isi **Form Uji Kirim Data (POST)** (`username=admin_demo`, `password=rahasia123`), lalu klik **Kirim Data Uji**.
  2. Di Wireshark, cari paket `POST /login HTTP/1.1` -> klik kanan -> **Follow -> HTTP Stream**.
  3. **Bukti:** Header, URL, dan payload `username=admin_demo&password=rahasia123` terbaca jelas dalam bentuk **plaintext**.
- **HTTPS (Port 443):**
  1. Klik tombol **Buka via HTTPS (Port 443)** atau buka `https://<IP_TAILSCALE>/` (*Advanced -> Proceed*), lalu kirim form dummy yang sama.
  2. Di Wireshark, filter `tls && tcp.port == 443`, pilih paket `Application Data` -> klik kanan -> **Follow -> TCP Stream**.
  3. **Bukti:** Terlihat proses **TLS Handshake** (`Client Hello`, `Server Hello`, `Certificate`) dan payload terenkripsi (*ciphertext*) — username dan password tidak dapat dibaca.

Untuk panduan operasional tim, pembagian peran, troubleshooting, dan kisi-kisi Q&A dosen, lihat **[PANDUAN_DEMO_TIM.md](PANDUAN_DEMO_TIM.md)**.
