"""
config.py — Configuration manager for MSafe PC.
Stores settings as JSON in ./config/msafe_config.json.
"""

import os
import json
import threading

DEFAULTS = {
    "clean_interval":  "10",
    "cpu_threshold":   "80",
    "ram_threshold":   "85",
    "log_max_mb":      "10",
    "log_path":        "./logs/msafe.log",
    "cache_path":      "./cache/",
    "start_minimized": "false",
    "auto_kill":       "false",
}

CONFIG_PATH = "./config/msafe_config.json"


class Config:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = dict(DEFAULTS)
        self._load()

    def _load(self):
        os.makedirs(os.path.dirname(os.path.abspath(CONFIG_PATH)), exist_ok=True)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                with self._lock:
                    self._data.update(loaded)
            except Exception:
                pass

    def save(self):
        os.makedirs(os.path.dirname(os.path.abspath(CONFIG_PATH)), exist_ok=True)
        with self._lock:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)

    def get(self, key: str, default=None):
        with self._lock:
            return self._data.get(key, default or DEFAULTS.get(key, ""))

    def set(self, key: str, value):
        with self._lock:
            self._data[key] = str(value)
