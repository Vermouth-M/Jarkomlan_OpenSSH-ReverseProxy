#!/bin/sh
set -e

SSL_DIR="/usr/local/apache2/conf/ssl"
CERT_FILE="${SSL_DIR}/server.crt"
KEY_FILE="${SSL_DIR}/server.key"
SSL_CN="${SSL_CN:-localhost}"
SSL_DAYS="${SSL_DAYS:-365}"

mkdir -p "${SSL_DIR}"

if [ ! -f "${CERT_FILE}" ] || [ ! -f "${KEY_FILE}" ]; then
    echo "[SSL] Sertifikat belum ditemukan. Men-generate self-signed certificate dengan OpenSSL..."
    openssl req -x509 -nodes -days "${SSL_DAYS}" -newkey rsa:2048 \
        -keyout "${KEY_FILE}" \
        -out "${CERT_FILE}" \
        -subj "/C=ID/ST=Jawa Timur/L=Surabaya/O=Praktikum Jarkomlan/OU=Reverse Proxy Demo/CN=${SSL_CN}" \
        -addext "subjectAltName=DNS:localhost,DNS:${SSL_CN},IP:127.0.0.1"
    chmod 600 "${KEY_FILE}"
    chmod 644 "${CERT_FILE}"
    echo "[SSL] Sertifikat berhasil dibuat: ${CERT_FILE} dan ${KEY_FILE}"
else
    echo "[SSL] Menggunakan sertifikat yang sudah ada di ${SSL_DIR}"
fi

# Validasi konfigurasi Apache sebelum start
httpd -t

exec "$@"
