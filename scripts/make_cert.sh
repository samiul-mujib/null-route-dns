#!/usr/bin/env bash
# make_cert.sh - makes the self-signed DoT certificate for our lab.
# Run once before the first "docker compose up --build".
# The key is created on your own machine and is never committed (see .gitignore).
cd "$(dirname "$0")/.." || exit 1
if [ -f lab/server.key ] && [ -f lab/server.pem ]; then
    echo "lab/server.key and lab/server.pem already exist, nothing to do."
    exit 0
fi
# MSYS_NO_PATHCONV stops Git Bash on Windows from changing "/CN=..." into a file path
MSYS_NO_PATHCONV=1 openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
    -keyout lab/server.key -out lab/server.pem \
    -subj "/CN=unbound.lab" -addext "subjectAltName=DNS:unbound.lab"
echo "Made lab/server.key and lab/server.pem (valid 365 days)."
