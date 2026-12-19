import datetime
import html
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "5000"))
GROUP_NAME = os.environ.get("GROUP_NAME", "Demo Reverse Proxy & HTTPS - Kelompok X")
HOSTNAME = socket.gethostname()
MAX_POST_BYTES = 1024


class BackendHandler(BaseHTTPRequestHandler):
    def _collect_info(self):
        proto = self.headers.get("X-Forwarded-Proto", "http").lower()
        default_port = "443" if proto == "https" else "80"
        forwarded_port = self.headers.get("X-Forwarded-Port", default_port)
        return {
            "group_name": GROUP_NAME,
            "backend_hostname": HOSTNAME,
            "method": self.command,
            "path": self.path,
            "protocol": proto,
            "forwarded_port": forwarded_port,
            "x_forwarded_for": self.headers.get("X-Forwarded-For", "(tidak ada)"),
            "x_real_ip": self.headers.get("X-Real-IP", "(tidak ada)"),
            "x_forwarded_host": self.headers.get("X-Forwarded-Host", "(tidak ada)"),
            "x_forwarded_server": self.headers.get("X-Forwarded-Server", "(tidak ada)"),
            "host_header": self.headers.get("Host", "(tidak ada)"),
            "direct_peer_ip": self.client_address[0],
            "user_agent": self.headers.get("User-Agent", "(tidak ada)"),
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            ),
        }

    def _send_html(self, content: str, status: int = 200):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"OK\n")
            return

        info = self._collect_info()

        if self.path == "/api/info":
            payload = json.dumps(info, indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        is_https = info["protocol"] == "https"
        badge_class = "https" if is_https else "http"
        badge_text = (
            "Protokol aktif: HTTPS (Port 443) — Trafik terenkripsi TLS (sertifikat OpenSSL)"
            if is_https
            else "Protokol aktif: HTTP (Port 80) — Trafik plaintext (tidak terenkripsi, terbaca di Wireshark)"
        )

        rows = [
            ("Protokol (X-Forwarded-Proto)", f"{info['protocol'].upper()} (Port {info['forwarded_port']})"),
            ("X-Forwarded-For", info["x_forwarded_for"]),
            ("X-Real-IP", info["x_real_ip"]),
            ("X-Forwarded-Host", info["x_forwarded_host"]),
            ("X-Forwarded-Server", info["x_forwarded_server"]),
            ("Host Header", info["host_header"]),
            ("Direct Peer IP (Apache Proxy)", info["direct_peer_ip"]),
            ("Backend Container Hostname", info["backend_hostname"]),
            ("Request", f"{info['method']} {info['path']}"),
            ("User-Agent", info["user_agent"]),
            ("Waktu Server", info["timestamp_utc"]),
        ]

        table_rows = "\n".join(
            f"        <tr><th>{html.escape(k)}</th><td><code>{html.escape(v)}</code></td></tr>"
            for k, v in rows
        )

        page = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(info['group_name'])}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
      margin: 0;
      padding: 2rem 1rem 3rem;
      display: flex;
      justify-content: center;
      line-height: 1.55;
    }}
    main {{
      width: 100%;
      max-width: 780px;
    }}
    .card {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 1.5rem 1.75rem;
      margin-bottom: 1.25rem;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    }}
    h1 {{
      margin: 0 0 0.4rem 0;
      font-size: 1.5rem;
      color: #f8fafc;
    }}
    h2 {{
      margin: 0 0 0.5rem 0;
      font-size: 1.15rem;
      color: #f8fafc;
    }}
    .subtitle {{
      margin: 0 0 1.1rem 0;
      color: #94a3b8;
      font-size: 0.93rem;
    }}
    .status-bar {{
      padding: 0.85rem 1rem;
      border-radius: 8px;
      font-weight: 600;
      font-size: 0.92rem;
      margin-bottom: 1rem;
    }}
    .status-bar.https {{
      background: #064e3b;
      color: #6ee7b7;
      border: 1px solid #10b981;
    }}
    .status-bar.http {{
      background: #7c2d12;
      color: #fdba74;
      border: 1px solid #f97316;
    }}
    .switch-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
    }}
    .switch-links a {{
      display: inline-flex;
      align-items: center;
      padding: 0.6rem 1rem;
      border-radius: 8px;
      border: 1px solid #475569;
      background: #0f172a;
      color: #f8fafc;
      text-decoration: none;
      font-weight: 600;
      font-size: 0.9rem;
    }}
    .switch-links a:hover {{
      border-color: #38bdf8;
      color: #38bdf8;
    }}
    .field {{
      margin-bottom: 1rem;
    }}
    label {{
      display: block;
      font-weight: 600;
      margin-bottom: 0.35rem;
      font-size: 0.9rem;
      color: #cbd5e1;
    }}
    input[type="text"],
    input[type="password"] {{
      width: 100%;
      padding: 0.65rem 0.8rem;
      border: 1px solid #475569;
      border-radius: 8px;
      font-size: 0.95rem;
      background: #0f172a;
      color: #f8fafc;
    }}
    button[type="submit"] {{
      padding: 0.65rem 1.25rem;
      border: none;
      border-radius: 8px;
      background: #2563eb;
      color: #ffffff;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
    }}
    button[type="submit"]:hover {{
      background: #1d4ed8;
    }}
    .form-error {{
      display: none;
      margin-bottom: 1rem;
      padding: 0.65rem 0.85rem;
      border-radius: 8px;
      background: #7f1d1d;
      color: #fecaca;
      border: 1px solid #ef4444;
      font-size: 0.9rem;
    }}
    .form-error.visible {{
      display: block;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
    }}
    th, td {{
      text-align: left;
      padding: 0.6rem 0.7rem;
      border-bottom: 1px solid #334155;
      vertical-align: top;
    }}
    th {{
      width: 38%;
      color: #cbd5e1;
      font-weight: 600;
    }}
    td code {{
      color: #38bdf8;
      word-break: break-all;
    }}
    .footer {{
      margin-top: 1rem;
      font-size: 0.82rem;
      color: #94a3b8;
    }}
  </style>
</head>
<body>
  <main>
    <section class="card">
      <h1>{html.escape(info['group_name'])}</h1>
      <p class="subtitle">Arsitektur Apache Reverse Proxy (HTTP 80 &amp; HTTPS 443 OpenSSL) + Backend Service Terisolasi</p>
      <div class="status-bar {badge_class}">{badge_text}</div>
      <nav class="switch-links" aria-label="Pindah protokol">
        <a id="link-http" href="http://localhost/">Buka via HTTP (Port 80)</a>
        <a id="link-https" href="https://localhost/">Buka via HTTPS (Port 443)</a>
      </nav>
    </section>

    <section class="card">
      <h2>Form Uji Kirim Data (POST) — Demo Wireshark</h2>
      <p class="subtitle">
        Kirim kredensial dummy via HTTP lalu ulangi via HTTPS sambil melakukan capture di Wireshark untuk membandingkan payload plaintext vs terenkripsi TLS.
      </p>
      <div id="form-error" class="form-error" role="alert"></div>
      <form id="demo-form" action="/login" method="post" novalidate>
        <div class="field">
          <label for="username">Username (dummy)</label>
          <input id="username" name="username" type="text" placeholder="contoh: mahasiswa_jarkom" autocomplete="username" required>
        </div>
        <div class="field">
          <label for="password">Password (dummy)</label>
          <input id="password" name="password" type="password" placeholder="contoh: rahasia123" autocomplete="current-password" required>
        </div>
        <button id="submit-btn" type="submit">Kirim Data Uji</button>
      </form>
    </section>

    <section class="card">
      <h2>Bukti Request Melewati Reverse Proxy</h2>
      <table>
        <tbody>
{table_rows}
        </tbody>
      </table>
      <p class="footer">
        Endpoint JSON: <code>/api/info</code> | Healthcheck: <code>/health</code> | POST Handler: <code>/login</code>
      </p>
    </section>
  </main>

  <script>
    (function () {{
      var host = window.location.hostname || "localhost";
      document.getElementById("link-http").href = "http://" + host + "/";
      document.getElementById("link-https").href = "https://" + host + "/";

      var form = document.getElementById("demo-form");
      var errorEl = document.getElementById("form-error");
      var submitBtn = document.getElementById("submit-btn");

      form.addEventListener("submit", function (event) {{
        var user = document.getElementById("username").value.trim();
        var pass = document.getElementById("password").value.trim();
        if (!user || !pass) {{
          event.preventDefault();
          errorEl.textContent = "Isi username dan password dummy terlebih dahulu sebelum mengirim.";
          errorEl.classList.add("visible");
          return;
        }}
        errorEl.classList.remove("visible");
        submitBtn.textContent = "Mengirim...";
      }});
    }})();
  </script>
</body>
</html>
"""
        self._send_html(page)

    def do_POST(self):
        info = self._collect_info()
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0

        read_len = max(0, min(content_length, MAX_POST_BYTES))
        raw_body = self.rfile.read(read_len).decode("utf-8", errors="replace") if read_len > 0 else ""
        safe_body = html.escape(raw_body) if raw_body else "(kosong - kirim request POST dari halaman utama)"

        is_https = info["protocol"] == "https"
        badge_class = "https" if is_https else "http"
        proto_label = "HTTPS (Terenkripsi TLS)" if is_https else "HTTP (Plaintext)"

        page = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Hasil Pengiriman POST - {html.escape(info['group_name'])}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #e2e8f0;
      margin: 0;
      padding: 2rem 1rem;
      display: flex;
      justify-content: center;
      line-height: 1.55;
    }}
    main {{
      width: 100%;
      max-width: 720px;
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 1.75rem;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    }}
    h1 {{ margin: 0 0 0.75rem 0; font-size: 1.35rem; color: #f8fafc; }}
    .tag {{
      display: inline-block;
      padding: 0.4rem 0.8rem;
      border-radius: 8px;
      font-weight: 600;
      margin-bottom: 1rem;
      font-size: 0.9rem;
    }}
    .tag.https {{ background: #064e3b; color: #6ee7b7; border: 1px solid #10b981; }}
    .tag.http {{ background: #7c2d12; color: #fdba74; border: 1px solid #f97316; }}
    pre {{
      background: #0f172a;
      border: 1px solid #334155;
      color: #38bdf8;
      padding: 0.9rem 1rem;
      border-radius: 8px;
      overflow-x: auto;
      font-size: 0.92rem;
    }}
    .meta {{ color: #cbd5e1; font-size: 0.92rem; margin: 0.35rem 0; }}
    .meta code {{ color: #38bdf8; }}
    a {{
      display: inline-flex;
      align-items: center;
      padding: 0.65rem 1.15rem;
      margin-top: 1rem;
      border-radius: 8px;
      background: #2563eb;
      color: #ffffff;
      text-decoration: none;
      font-weight: 600;
      font-size: 0.92rem;
    }}
    a:hover {{ background: #1d4ed8; }}
  </style>
</head>
<body>
  <main>
    <h1>Request POST Diterima oleh Backend (via Apache Reverse Proxy)</h1>
    <div class="tag {badge_class}">Protokol: {proto_label} | Port: {html.escape(info['forwarded_port'])}</div>
    <p class="meta"><strong>X-Forwarded-For:</strong> <code>{html.escape(info['x_forwarded_for'])}</code></p>
    <p class="meta"><strong>X-Real-IP:</strong> <code>{html.escape(info['x_real_ip'])}</code></p>
    <p class="meta"><strong>Direct Peer IP (Apache Proxy):</strong> <code>{html.escape(info['direct_peer_ip'])}</code></p>
    <p class="meta"><strong>Body POST yang diterima server:</strong></p>
    <pre>{safe_body}</pre>
    <p class="meta">
      Cek di Wireshark: pada port 80 teks di atas muncul persis seperti ini di <strong>Follow HTTP/TCP Stream</strong>,
      sedangkan pada port 443 hanya muncul paket <strong>TLS Application Data</strong> terenkripsi.
    </p>
    <a href="/">Kembali ke Halaman Uji</a>
  </main>
</body>
</html>
"""
        self._send_html(page)

    def log_message(self, format, *args):
        print(f"[BACKEND] {self.client_address[0]} - {format % args}", flush=True)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), BackendHandler)
    print(f"[BACKEND] Server berjalan di http://0.0.0.0:{PORT} ({GROUP_NAME})", flush=True)
    server.serve_forever()
