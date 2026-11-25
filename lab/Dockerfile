# our DNS server for the lab (Unbound on Alpine)
FROM alpine:3.20

RUN apk add --no-cache unbound openssl

# self-signed cert so we can test DNS over TLS
RUN mkdir -p /etc/unbound/certs
COPY server.key /etc/unbound/certs/server.key
COPY server.pem /etc/unbound/certs/server.pem
COPY unbound.conf /etc/unbound/unbound.conf

EXPOSE 53/udp 53/tcp 853/tcp
CMD ["unbound", "-d", "-c", "/etc/unbound/unbound.conf"]
