
# logger.py - Bradley
# Writes one JSON line per lookup (adds a timestamp).
# Don't log client IPs (privacy part of the project).

import json
import os
import time
import threading

from resolver import config

# Prevent multiple threads from writing to the log simultaneously.
_log_lock = threading.Lock()


def log(record):
    record = {"time": round(time.time(), 3), **record}
    line = json.dumps(record)

    os.makedirs(os.path.dirname(config.LOG_FILE) or ".", exist_ok=True)

    # Keep each log entry together.
    with _log_lock:
        print(line, flush=True)
        with open(config.LOG_FILE, "a") as f:
            f.write(line + "\n")
