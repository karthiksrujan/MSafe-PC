"""
logger.py — Event logger for MSafe PC.
Writes timestamped events to a rotating log file.
"""

import os
import datetime
import threading
from pathlib import Path
from config import Config


class EventLogger:
    """Thread-safe logger that writes to a rotating text file."""

    def __init__(self, config: Config):
        self._config = config
        self._lock   = threading.Lock()
        self._ensure_log_dir()

    def _log_path(self) -> str:
        return self._config.get("log_path", "./logs/msafe.log")

    def _max_mb(self) -> int:
        return int(self._config.get("log_max_mb", 10))

    def _ensure_log_dir(self):
        path = self._log_path()
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    def log(self, event_type: str, detail: str, status: str = "OK"):
        """Append one log line. Rotates file if it exceeds max size."""
        ts   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}]  [{event_type:<12}]  {status:<8}  {detail}\n"
        with self._lock:
            path = self._log_path()
            # Rotate if too big
            try:
                if os.path.exists(path):
                    size_mb = os.path.getsize(path) / 1024 / 1024
                    if size_mb > self._max_mb():
                        os.rename(path, path + ".bak")
            except Exception:
                pass
            try:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(line)
            except Exception:
                pass

    def get_recent(self, n: int = 100) -> list:
        """Return the last `n` log lines as list of dicts."""
        path = self._log_path()
        if not os.path.exists(path):
            return []
        with self._lock:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.readlines()[-n:]
            except Exception:
                return []

        result = []
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            try:
                # Format: [YYYY-MM-DD HH:MM:SS]  [TYPE        ]  STATUS    detail
                ts_end  = line.index("]") + 1
                rest    = line[ts_end:].strip()
                parts   = rest.split(None, 2)
                result.append({
                    "ts":     line[1:ts_end - 1],
                    "type":   parts[0].strip("[]") if len(parts) > 0 else "",
                    "status": parts[1] if len(parts) > 1 else "",
                    "detail": parts[2] if len(parts) > 2 else "",
                })
            except Exception:
                result.append({"ts": "", "type": "RAW", "status": "", "detail": line})
        return result
