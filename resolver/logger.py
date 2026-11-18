# logger.py - Bradley
# Writes one JSON line per lookup (adds a timestamp).
# Don't log client IPs (privacy part of the project).
#
# TODO Bradley:
#   - add a threading.Lock for the file writes
#   - make sure each line has what the experiments need
#     (cache, transport, delay_ms, retries, bytes, rejected, rcode)
import json
import os
import time

from resolver import config


def log(record):
    record = {"time": round(time.time(), 3), **record}
    line = json.dumps(record)
    print(line, flush=True)
    os.makedirs(os.path.dirname(config.LOG_FILE) or ".", exist_ok=True)
    with open(config.LOG_FILE, "a") as f:
        f.write(line + "\n")
