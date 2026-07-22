"""
cleaner.py — Cache engine for MSafe PC.
Deletes temp files, browser caches, DNS cache, prefetch, and more.
Runs on Windows; gracefully skips unavailable targets on other OS.
"""

import os
import shutil
import glob
import subprocess
import platform
import threading
from pathlib import Path
from config import Config


class CacheEngine:
    """
    Handles all cache-cleaning operations.
    Each method targets a specific cache category.
    Returns a result dict: {freed_mb, files_deleted, errors}.
    """

    def __init__(self, config: Config):
        self._config = config
        self._lock   = threading.Lock()
        self._on_windows = platform.system() == "Windows"

    # ── PUBLIC: CLEAN SELECTED TARGETS ─────────────────────────
    def clean(self, targets: set) -> dict:
        """
        Clean the selected cache targets.
        `targets` is a set of string keys, e.g. {'temp_user', 'dns_cache'}.
        """
        total_freed = 0.0
        total_files = 0
        errors      = []

        handlers = {
            "temp_user":     self._clean_user_temp,
            "temp_win":      self._clean_windows_temp,
            "prefetch":      self._clean_prefetch,
            "browser_cache": self._clean_browser_cache,
            "thumb_cache":   self._clean_thumbnail_cache,
            "recycle_bin":   self._clean_recycle_bin,
            "event_logs":    self._clean_event_logs,
            "dns_cache":     self._flush_dns,
        }

        with self._lock:
            for key in targets:
                if key in handlers:
                    try:
                        freed, count = handlers[key]()
                        total_freed += freed
                        total_files += count
                    except Exception as e:
                        errors.append(f"{key}: {e}")

        return {
            "freed_mb":      total_freed,
            "files_deleted": total_files,
            "errors":        errors,
        }

    # ── HANDLERS ───────────────────────────────────────────────

    def _clean_user_temp(self) -> tuple:
        """Delete all files in %TEMP% / /tmp."""
        if self._on_windows:
            path = os.environ.get("TEMP", "")
        else:
            path = "/tmp"
        return self._delete_files_in(path)

    def _clean_windows_temp(self) -> tuple:
        """Delete files in C:\\Windows\\Temp (may need admin)."""
        if self._on_windows:
            path = r"C:\Windows\Temp"
        else:
            return 0.0, 0
        return self._delete_files_in(path)

    def _clean_prefetch(self) -> tuple:
        """Delete Windows prefetch files (needs admin)."""
        if not self._on_windows:
            return 0.0, 0
        path = r"C:\Windows\Prefetch"
        return self._delete_files_in(path, pattern="*.pf")

    def _clean_browser_cache(self) -> tuple:
        """Delete Chrome, Edge, Firefox cache directories."""
        freed = 0.0
        count = 0

        if self._on_windows:
            local = os.environ.get("LOCALAPPDATA", "")
            appdata = os.environ.get("APPDATA", "")
            user = os.environ.get("USERPROFILE", "")
            browser_paths = [
                # Chrome
                os.path.join(local,   "Google", "Chrome", "User Data",
                             "Default", "Cache"),
                # Edge
                os.path.join(local,   "Microsoft", "Edge", "User Data",
                             "Default", "Cache"),
                # Firefox
                os.path.join(appdata, "Mozilla", "Firefox", "Profiles"),
                # Brave
                os.path.join(local,   "BraveSoftware", "Brave-Browser",
                             "User Data", "Default", "Cache"),
                # Opera
                os.path.join(appdata, "Opera Software",
                             "Opera Stable", "Cache"),
            ]
        else:
            # Linux paths for dev/testing
            home = str(Path.home())
            browser_paths = [
                os.path.join(home, ".cache", "google-chrome"),
                os.path.join(home, ".cache", "chromium"),
                os.path.join(home, ".cache", "mozilla"),
            ]

        for bp in browser_paths:
            if os.path.isdir(bp):
                f, c = self._delete_dir_contents(bp)
                freed += f
                count += c

        return freed, count

    def _clean_thumbnail_cache(self) -> tuple:
        """Delete Windows Explorer thumbnail cache."""
        if not self._on_windows:
            return 0.0, 0
        local = os.environ.get("LOCALAPPDATA", "")
        path  = os.path.join(local, "Microsoft", "Windows",
                             "Explorer")
        return self._delete_files_in(path, pattern="thumbcache_*.db")

    def _clean_recycle_bin(self) -> tuple:
        """Empty the recycle bin (Windows only)."""
        if not self._on_windows:
            return 0.0, 0
        try:
            subprocess.run(
                ["powershell.exe", "-Command",
                 "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"],
                capture_output=True, timeout=30)
            return 5.0, 1   # Approximate
        except Exception:
            return 0.0, 0

    def _clean_event_logs(self) -> tuple:
        """Clear old Windows event logs via wevtutil."""
        if not self._on_windows:
            return 0.0, 0
        try:
            result = subprocess.run(
                ["powershell.exe", "-Command",
                 'Get-EventLog -List | ForEach-Object { '
                 'Clear-EventLog $_.Log -ErrorAction SilentlyContinue }'],
                capture_output=True, timeout=60)
            return 2.0, 1
        except Exception:
            return 0.0, 0

    def _flush_dns(self) -> tuple:
        """Flush the DNS resolver cache."""
        try:
            if self._on_windows:
                subprocess.run(["ipconfig", "/flushdns"],
                               capture_output=True, timeout=10)
            else:
                subprocess.run(["sudo", "resolvectl", "flush-caches"],
                               capture_output=True, timeout=10)
            return 0.1, 1
        except Exception:
            return 0.0, 0

    # ── HELPERS ────────────────────────────────────────────────

    def _delete_files_in(self, directory: str,
                          pattern: str = "*") -> tuple:
        """Delete all files matching `pattern` in `directory`."""
        if not directory or not os.path.isdir(directory):
            return 0.0, 0
        freed  = 0.0
        count  = 0
        search = os.path.join(directory, pattern)
        for fp in glob.glob(search):
            try:
                size   = os.path.getsize(fp)
                os.remove(fp)
                freed += size / 1024 / 1024
                count += 1
            except (PermissionError, OSError):
                pass
        return freed, count

    def _delete_dir_contents(self, directory: str) -> tuple:
        """Recursively delete all contents of a directory."""
        if not os.path.isdir(directory):
            return 0.0, 0
        freed = 0.0
        count = 0
        for root, dirs, files in os.walk(directory, topdown=False):
            for name in files:
                fp = os.path.join(root, name)
                try:
                    freed += os.path.getsize(fp) / 1024 / 1024
                    os.remove(fp)
                    count += 1
                except (PermissionError, OSError):
                    pass
            for name in dirs:
                dp = os.path.join(root, name)
                try:
                    shutil.rmtree(dp, ignore_errors=True)
                    count += 1
                except Exception:
                    pass
        return freed, count
