# config.py - Sami
# All settings in one place. Each one can be changed with an environment
# variable in docker-compose.yml so we don't have to edit code for tests.
import os

LISTEN_HOST = os.getenv("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.getenv("LISTEN_PORT", "5353"))

UPSTREAM_IP = os.getenv("UPSTREAM_IP", "172.28.0.10")   # the Unbound container
UPSTREAM_PORT = int(os.getenv("UPSTREAM_PORT", "53"))     # plain DNS
UPSTREAM_TLS_PORT = int(os.getenv("UPSTREAM_TLS_PORT", "853"))  # DNS over TLS
TRANSPORT = os.getenv("TRANSPORT", "udp")                 # "udp" or "dot"

TIMEOUT = float(os.getenv("TIMEOUT", "2.0"))   # seconds to wait for one upstream reply
RETRIES = int(os.getenv("RETRIES", "1"))       # extra tries after a timeout

STALE_GRACE = int(os.getenv("STALE_GRACE", "300"))  # keep expired answers this long (extension)
STALE_TTL = int(os.getenv("STALE_TTL", "30"))       # TTL given to a stale answer (extension)

LOG_FILE = os.getenv("LOG_FILE", "logs/resolver.jsonl")
