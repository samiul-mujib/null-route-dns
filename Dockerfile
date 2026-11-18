# image for the resolver and the fake server (code folder is mounted, so just restart after edits)
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY resolver ./resolver
COPY tests ./tests

EXPOSE 5353/udp 5353/tcp
