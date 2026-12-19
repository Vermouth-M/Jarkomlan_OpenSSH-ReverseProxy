# Panduan Demo Tim: Apache Reverse Proxy + HTTPS (OpenSSL) + Wireshark + Nmap

Panduan operasional ini memudahkan seluruh anggota kelompok saat menjalankan, menguji, dan mendemokan arsitektur **Reverse Proxy (Apache HTTP Server) + HTTPS (OpenSSL)** dan **Backend Service terisolasi** di PC Lab maupun jarak jauh via **Tailscale**.

**Identitas Kelompok** *(sesuaikan di sini dan pada `GROUP_NAME` di `docker-compose.yml`)*:
1. Anggota 1 (`NIM`)
2. Anggota 2 (`NIM`)
3. Anggota 3 (`NIM`)
4. Anggota 4 (`NIM`)

---

## 1. Gambaran Arsitektur Demo

```mermaid
flowchart LR
    subgraph Client["Client (VM Client / Laptop via Tailscale)"]
        Browser["Browser (HTTP & HTTPS + Form POST)"]
        Nmap["Nmap Port Scan"]
        Wireshark["Wireshark Capture"]
    end

    subgraph DockerHost["Server Kelompok (Docker Host)"]
        subgraph Proxy["Container: apache-reverse-proxy"]
            P80["Port 80: HTTP (Plaintext)"]
            P443["Port 443: HTTPS (TLS OpenSSL)"]
        end

        subgraph Internal["Docker Internal Bridge (internal_net)"]
            Backend["Container: isolated-backend\nPython HTTP Server :5000\n(TIDAK diekspos ke Host)"]
        end

        P80 -->|"ProxyPass -> http://backend:5000/"| Backend
        P443 -->|"ProxyPass -> http://backend:5000/"| Backend
    end

    Browser -->|"http://IP_SERVER/"| P80
    Browser -->|"https://IP_SERVER/"| P443
    Nmap -->|"nmap -sV -p 80,443,5000"| Proxy
    Wireshark -.->|"Capture & bandingkan paket"| Browser
```

---

## 2. Pembagian Peran Saat Demo (4 Orang)

| Peran | Tugas Utama Saat Demo |
| :--- | :--- |
| **Orang 1: Operator Server** | Menyalakan Docker (`docker compose up -d --build`), menjalankan `.\test_demo.ps1`, cek IP server/Tailscale, menampilkan sertifikat OpenSSL jika diminta, dan **mematikan Docker (`docker compose down`) saat selesai**. |
| **Orang 2: Operator Client (Browser & Nmap)** | Menjalankan `nmap -sV -p 80,443,5000 <IP_SERVER>` untuk membuktikan isolasi backend, membuka halaman HTTP & HTTPS, menunjukkan header `X-Forwarded-For`/`X-Real-IP`, serta mengirim form POST dummy. |
| **Orang 3: Operator Wireshark** | Menjalankan capture paket, memasang filter port 80/443, lalu membuka *Follow HTTP Stream* (port 80) dan *Follow TCP Stream* (port 443). |
| **Orang 4: Presenter & Q&A** | Menjelaskan arsitektur Reverse Proxy + Backend terisolasi, perbedaan plaintext vs TLS terenkripsi, dan menjawab pertanyaan dosen. |

---

## 3. Langkah Demo Urut (Step-by-Step)

### Langkah 1: Pastikan Port 80 & 443 Kosong
Cek container yang sedang berjalan agar tidak bentrok dengan kelompok sebelumnya:
```bash
docker ps
```

### Langkah 2: Nyalakan Server & Self-Check
Jalankan dari root folder proyek:
```bash
docker compose up -d --build
```
Jalankan skrip self-check otomatis dari PowerShell:
```powershell
.\test_demo.ps1
```
Pastikan seluruh baris pengujian berstatus `[PASS]`.

### Langkah 3: Catat IP Server
- **Via Tailscale:** `tailscale ip -4` (format `100.x.y.z`)
- **Via LAN (Windows):** `ipconfig`
- **Via LAN (Linux/VM):** `ip -4 addr`

Anggap IP tersebut sebagai `<IP_SERVER>`.

### Langkah 4: Verifikasi Port & Isolasi Backend dengan Nmap (dari Client)
```bash
nmap -sV -p 80,443,5000 <IP_SERVER>
```
**Bukti yang ditunjukkan ke dosen:**
- `80/tcp   open  http      Apache httpd`
- `443/tcp  open  ssl/http  Apache httpd`
- `5000/tcp closed/filtered` -> Membuktikan container backend terisolasi di jaringan internal Docker dan hanya bisa diakses lewat Apache Reverse Proxy.

### Langkah 5: Capture Wireshark Port 80 (HTTP Plaintext)
1. Buka **Wireshark** di Client, pilih interface yang sesuai (`Tailscale`, `Ethernet`/`Wi-Fi`, atau `Npcap Loopback Adapter` untuk lokal).
2. Mulai capture dengan display filter:
   ```text
   tcp.port == 80 || tcp.port == 443
   ```
3. Buka `http://<IP_SERVER>/` di browser:
   - Tunjukkan badge **HTTP (Port 80)** serta tabel **Bukti Request Melewati Reverse Proxy** (`X-Forwarded-For`, `X-Real-IP`, dan `Direct Peer IP` milik container Apache).
4. Pada **Form Uji Kirim Data (POST)**, isi kredensial dummy (misal `username`: `demo_http`, `password`: `rahasia123`) lalu klik **Kirim Data Uji**.
5. Di Wireshark, filter `http`, cari paket `POST /login HTTP/1.1` -> klik kanan -> **Follow -> HTTP Stream**.
6. **Bukti:** Header, URL, dan payload `username=demo_http&password=rahasia123` terbaca jelas (*plaintext*).

### Langkah 6: Capture Wireshark Port 443 (HTTPS Terenkripsi)
1. Klik tombol **Buka via HTTPS (Port 443)** atau buka `https://<IP_SERVER>/`.
2. Klik **Advanced -> Proceed** (normal untuk sertifikat *self-signed* OpenSSL).
3. Isi form dummy yang sama (`username`: `demo_https`, `password`: `rahasia123`) lalu klik **Kirim Data Uji**.
4. Di Wireshark, pasang filter `tls && tcp.port == 443`, pilih paket `Application Data` -> klik kanan -> **Follow -> TCP Stream**.
5. **Bukti:** Hanya terlihat proses *TLS Handshake* (`Client Hello`, `Server Hello`, `Certificate`) dan data terenkripsi acak. Username dan password tidak terbaca.

### Langkah 7: Cek / Generate Ulang Sertifikat OpenSSL (Jika Diminta Dosen)
Tampilkan detail sertifikat aktif:
```bash
docker exec apache-reverse-proxy openssl x509 -in /usr/local/apache2/conf/ssl/server.crt -noout -text
```
Jika diminta generate ulang sertifikat dengan IP server secara langsung:
```bash
docker exec apache-reverse-proxy openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /usr/local/apache2/conf/ssl/server.key \
  -out /usr/local/apache2/conf/ssl/server.crt \
  -subj "/C=ID/ST=Jawa Timur/L=Surabaya/O=Praktikum Jarkomlan/OU=Reverse Proxy Demo/CN=<IP_SERVER>" \
  -addext "subjectAltName=IP:<IP_SERVER>,DNS:localhost"
docker restart apache-reverse-proxy
```

### Langkah 8 (WAJIB): Matikan Server Setelah Selesai Demo
Agar port `80` dan `443` tidak bentrok dengan kelompok selanjutnya:
```bash
docker compose down
```

---

## 4. Uji Mandiri dari Laptop Sendiri via Tailscale

1. Pastikan **Tailscale** aktif di Server dan di Laptop Client (tailnet yang sama / shared device).
2. Jalankan tes otomatis dari PowerShell laptop ke IP Tailscale server:
   ```powershell
   .\test_demo.ps1 -TargetHost 100.x.y.z
   ```
3. Lakukan uji Browser, Nmap, dan Wireshark (interface **Tailscale**) ke `100.x.y.z`.

---

## 5. Troubleshooting Cepat

| Masalah | Penyebab | Solusi |
| :--- | :--- | :--- |
| `Bind for 0.0.0.0:80 failed: port is already allocated` | Port `80` atau `443` masih dipakai container/aplikasi lain. | Jalankan `docker ps` lalu matikan container lain (`docker compose down` / `docker stop <nama>`). |
| Browser menampilkan *Your connection is not private* | Normal untuk sertifikat *self-signed* OpenSSL (bukan dari CA publik). | Klik **Advanced -> Proceed**. Enkripsi TLS tetap berjalan penuh. |
| Wireshark tidak menangkap paket | Salah pilih interface jaringan. | Pilih `Tailscale` (untuk VPN Tailscale), `Ethernet`/`Wi-Fi` (LAN), atau `Npcap Loopback Adapter` (tes `localhost`). |
| Perubahan `GROUP_NAME` belum muncul | Container belum di-recreate setelah edit `docker-compose.yml`. | Jalankan `docker compose up -d --force-recreate`. |

---

## 6. Ringkasan Q&A Dosen

1. **Apa bukti bahwa request benar-benar melewati Reverse Proxy, bukan langsung ke backend?**
   - Dari sisi luar (Nmap), port backend `5000` berstatus `closed`/`filtered` karena tidak di-publish ke host; hanya port `80` dan `443` milik Apache yang terbuka.
   - Dari sisi aplikasi, halaman backend menampilkan header `X-Forwarded-For` dan `X-Real-IP` (berisi IP client) serta `Direct Peer IP` yang merupakan IP internal container Apache di jaringan bridge Docker.
2. **Kenapa port 80 tidak otomatis redirect ke port 443?**
   - Sengaja tidak di-redirect di `proxy/conf/reverse-proxy.conf` agar kedua protokol bisa dibandingkan langsung dalam capture Wireshark (HTTP plaintext vs HTTPS terenkripsi TLS).
3. **Kenapa HTTPS tetap aman walau browser menampilkan peringatan "Not Secure" pada sertifikat self-signed?**
   - Peringatan browser hanya berarti penerbit sertifikat (CA) belum terdaftar secara publik. Enkripsi TLS tetap bekerja penuh melindungi data selama transmisi, terbukti pada capture Wireshark port 443 yang seluruh payload-nya terenkripsi.
