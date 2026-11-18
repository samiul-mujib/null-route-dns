# our DNS server for the lab (Unbound on Alpine)
FROM alpine:3.20

RUN apk add --no-cache unbound openssl

# self-signed cert so we can test DNS over TLS
RUN mkdir -p /etc/unbound/certs && \
    openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
      -subj "/CN=unbound.lab" \
      -keyout /etc/unbound/certs/server.key \
      -out /etc/unbound/certs/server.pem

COPY unbound.conf /etc/unbound/unbound.conf

EXPOSE 53/udp 53/tcp 853/tcp
CMD ["unbound", "-d", "-c", "/etc/unbound/unbound.conf"]
