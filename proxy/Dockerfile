FROM httpd:alpine

# Install OpenSSL untuk auto-generate self-signed certificate
RUN apk add --no-cache openssl

# Aktifkan modul: mod_proxy, mod_proxy_http, mod_ssl, mod_socache_shmcb, mod_headers
RUN sed -i \
    -e 's/^#\(LoadModule proxy_module modules\/mod_proxy.so\)/\1/' \
    -e 's/^#\(LoadModule proxy_http_module modules\/mod_proxy_http.so\)/\1/' \
    -e 's/^#\(LoadModule ssl_module modules\/mod_ssl.so\)/\1/' \
    -e 's/^#\(LoadModule socache_shmcb_module modules\/mod_socache_shmcb.so\)/\1/' \
    -e 's/^#\(LoadModule headers_module modules\/mod_headers.so\)/\1/' \
    /usr/local/apache2/conf/httpd.conf \
    && echo "" >> /usr/local/apache2/conf/httpd.conf \
    && echo "ServerName localhost" >> /usr/local/apache2/conf/httpd.conf \
    && echo "Include conf/extra/reverse-proxy.conf" >> /usr/local/apache2/conf/httpd.conf

COPY conf/reverse-proxy.conf /usr/local/apache2/conf/extra/reverse-proxy.conf
COPY entrypoint.sh /usr/local/bin/entrypoint.sh

# Pastikan format line-ending LF (aman untuk Windows) dan executable
RUN sed -i 's/\r$//' /usr/local/bin/entrypoint.sh \
    && chmod +x /usr/local/bin/entrypoint.sh \
    && mkdir -p /usr/local/apache2/conf/ssl

EXPOSE 80 443

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["httpd-foreground"]
