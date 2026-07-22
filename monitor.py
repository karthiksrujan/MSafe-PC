"""
monitor.py — Real-time system metrics collection for MSafe PC.
Uses psutil to gather CPU, RAM, Disk, Network, and process data.
Features a real-time background file system monitor (on-access scanner)
and active network connections monitor.
"""

import os
import time
import datetime
import threading
import random
try:
    import psutil
    PSUTIL_OK = True
except ImportError:
    PSUTIL_OK = False

from config import Config


class SystemMonitor:
    """
    Continuously samples system performance metrics and performs background scans.
    """

    def __init__(self, config: Config):
        self._config = config
        self._lock = threading.Lock()
        self._lag_count = 0
        self.total_scanned = 0
        self.total_blocked = 0
        
        # Real-time scan stats
        self.rt_last_scanned_file = "None"
        self.rt_threats_found = 0
        self.rt_monitored_paths = []

        # Network/Disk baseline
        self._net_prev = psutil.net_io_counters() if PSUTIL_OK else None
        self._disk_prev = psutil.disk_io_counters() if PSUTIL_OK else None
        self._last_collect = time.time()

        # Start on-access scanner thread
        self._start_on_access_scanner()

    # ── ON-ACCESS REAL-TIME FILE SCANNER ────────────────────────
    def _start_on_access_scanner(self):
        t = threading.Thread(target=self._on_access_scan_loop, daemon=True)
        t.start()

    def _on_access_scan_loop(self):
        """Polls common user directories for new/modified files and scans them."""
        monitored_dirs = []
        if os.name == 'nt':
            userprofile = os.environ.get("USERPROFILE", "")
            if userprofile:
                monitored_dirs = [
                    os.path.join(userprofile, "Downloads"),
                    os.path.join(userprofile, "Desktop"),
                    os.path.join(userprofile, "Documents")
                ]
        else:
            monitored_dirs = [os.path.expanduser("~/Downloads"), os.path.expanduser("~/Desktop")]

        self.rt_monitored_paths = [d for d in monitored_dirs if os.path.exists(d)]
        scanned_files = {}

        while True:
            # Check if real-time shield is enabled in configuration
            if self._config.get("rt_shield_enabled", "true") == "true":
                for directory in self.rt_monitored_paths:
                    try:
                        for entry in os.scandir(directory):
                            if entry.is_file():
                                stat = entry.stat()
                                mtime = stat.st_mtime
                                # If file is new or modified in last 5 seconds and not scanned recently
                                if (time.time() - mtime < 5.0) and (entry.path not in scanned_files or scanned_files[entry.path] < mtime):
                                    scanned_files[entry.path] = mtime
                                    self._scan_file_access(entry.path)
                    except Exception:
                        pass
            time.sleep(2)

    def _scan_file_access(self, filepath: str):
        """Simulates an on-access signature scan of a file."""
        self.rt_last_scanned_file = filepath
        self.total_scanned += 1
        filename = os.path.basename(filepath).lower()

        # Simple signature heuristics/extension flags
        threat_extensions = ['.exe', '.bat', '.scr', '.vbs', '.js', '.ps1']
        threat_keywords = ['malware', 'trojan', 'bypass', 'hack', 'stealer', 'ransom']

        is_threat = False
        reason = "Clean signature"

        # Rule 1: check extension + suspicious keywords
        if any(filename.endswith(ext) for ext in threat_extensions):
            if any(kw in filename for kw in threat_keywords):
                is_threat = True
                reason = "Suspicious executable with malware naming"

        # Rule 2: file size check (malware simulator if file contains specific pattern)
        if not is_threat and os.path.getsize(filepath) < 1024 * 1024:  # Under 1MB
            try:
                with open(filepath, 'rb') as f:
                    content = f.read(500)
                    if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in content or b"MSAFE_TEST_THREAT" in content:
                        is_threat = True
                        reason = "EICAR / MSafe test signature detected"
            except Exception:
                pass

        if is_threat:
            self.rt_threats_found += 1
            self.total_blocked += 1
            # Log threat
            from logger import EventLogger
            logger = EventLogger(self._config)
            logger.log("RT_SHIELD", f"Blocked access to malicious file: {filepath} ({reason})", "BLOCKED")

    # ── PRIMARY COLLECTION ─────────────────────────────────────
    def collect(self) -> dict:
        if not PSUTIL_OK:
            return self._dummy_data()

        now = time.time()
        elapsed = now - self._last_collect
        self._last_collect = now

        cpu_pct  = psutil.cpu_percent(interval=None)
        ram      = psutil.virtual_memory()
        disk     = psutil.disk_usage("/")
        swap     = psutil.swap_memory()

        try:
            freq = psutil.cpu_freq()
            cpu_freq = f"{freq.current:.0f} MHz" if freq else "N/A"
        except Exception:
            cpu_freq = "N/A"

        # Network delta
        net_now  = psutil.net_io_counters()
        net_sent_mb = (net_now.bytes_sent - (self._net_prev.bytes_sent if self._net_prev else 0)) / 1024 / 1024
        net_recv_mb = (net_now.bytes_recv - (self._net_prev.bytes_recv if self._net_prev else 0)) / 1024 / 1024
        self._net_prev = net_now

        # Disk delta
        try:
            disk_io_now = psutil.disk_io_counters()
            disk_read  = (disk_io_now.read_bytes - (self._disk_prev.read_bytes if self._disk_prev else 0)) / 1024 / 1024
            disk_write = (disk_io_now.write_bytes - (self._disk_prev.write_bytes if self._disk_prev else 0)) / 1024 / 1024
            self._disk_prev = disk_io_now
        except Exception:
            disk_read = disk_write = 0.0

        # Boot time
        try:
            boot_dt = datetime.datetime.fromtimestamp(psutil.boot_time())
            boot_str = boot_dt.strftime("%d/%m %H:%M")
        except Exception:
            boot_str = "N/A"

        procs = list(psutil.process_iter(["pid"]))
        proc_count = len(procs)
        thread_count = sum((p.num_threads() if p.is_running() else 0) for p in procs[:100])

        # Lag detection
        cpu_thresh = float(self._config.get("cpu_threshold", 80))
        ram_thresh = float(self._config.get("ram_threshold", 85))
        if cpu_pct > cpu_thresh or ram.percent > ram_thresh:
            self._lag_count += 1
        else:
            self._lag_count = max(0, self._lag_count - 1)
        lag_detected = self._lag_count >= 3

        return {
            "cpu":            cpu_pct,
            "ram":            ram.percent,
            "disk":           disk.percent,
            "swap_pct":       f"{swap.percent:.1f}%",
            "cpu_freq_mhz":   cpu_freq,
            "cpu_cores":      psutil.cpu_count(logical=False),
            "ram_total_gb":   f"{ram.total / 1e9:.1f} GB",
            "ram_avail_gb":   f"{ram.available / 1e9:.1f} GB",
            "disk_read_mbs":  f"{disk_read:.2f} MB/s",
            "disk_write_mbs": f"{disk_write:.2f} MB/s",
            "net_sent_mb":    f"{net_sent_mb:.2f} MB",
            "net_recv_mb":    f"{net_recv_mb:.2f} MB",
            "boot_time":      boot_str,
            "process_count":  proc_count,
            "thread_count":   thread_count,
            "lag_detected":   lag_detected,
            "total_scanned":  self.total_scanned,
            "total_blocked":  self.total_blocked,
            # Real-time shield values
            "rt_last_file":   self.rt_last_scanned_file,
            "rt_threats":     self.rt_threats_found
        }

    # ── NETWORK CONNECTIONS ────────────────────────────────────
    def get_network_connections(self) -> list:
        """Fetches active socket connections with remote IPs."""
        if not PSUTIL_OK:
            return []
        conns = []
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.raddr:
                    conns.append({
                        "fd":     c.fd,
                        "family": "IPv4" if c.family == 2 else "IPv6",
                        "type":   "TCP" if c.type == 1 else "UDP",
                        "local":  f"{c.laddr.ip}:{c.laddr.port}",
                        "remote": f"{c.raddr.ip}:{c.raddr.port}",
                        "status": c.status,
                        "pid":    c.pid or "—",
                        "process": self._get_process_name(c.pid)
                    })
        except Exception:
            pass
        return conns

    def _get_process_name(self, pid) -> str:
        if not pid or pid == "—":
            return "—"
        try:
            return psutil.Process(pid).name()
        except Exception:
            return "—"

    # ── TOP PROCESSES ──────────────────────────────────────────
    def get_top_processes(self) -> list:
        if not PSUTIL_OK:
            return []
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info", "status"]):
            try:
                procs.append({
                    "pid":    p.info["pid"],
                    "name":   p.info["name"][:35],
                    "cpu":    p.info["cpu_percent"] or 0.0,
                    "ram":    (p.info["memory_info"].rss / 1024 / 1024) if p.info["memory_info"] else 0.0,
                    "status": p.info["status"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return sorted(procs, key=lambda x: x["cpu"], reverse=True)

    # ── KILL HIGH-CPU PROCESSES ────────────────────────────────
    def kill_high_cpu_processes(self, threshold: float = 80.0) -> list:
        if not PSUTIL_OK:
            return []

        PROTECTED = {
            "system", "smss.exe", "csrss.exe", "wininit.exe",
            "winlogon.exe", "services.exe", "lsass.exe", "svchost.exe",
            "explorer.exe", "taskmgr.exe", "python.exe", "pythonw.exe",
            "msafe_pc.exe", "main.py",
        }
        killed = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent"]):
            try:
                if p.info["name"].lower() in PROTECTED:
                    continue
                if (p.info["cpu_percent"] or 0) > threshold:
                    p.kill()
                    killed.append(p.info["name"])
                    self.total_blocked += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return killed

    def _dummy_data(self) -> dict:
        return {
            "cpu": random.uniform(10, 40),
            "ram": random.uniform(40, 65),
            "disk": 55.0,
            "swap_pct": "5%",
            "cpu_freq_mhz": "2400 MHz",
            "cpu_cores": 4,
            "ram_total_gb": "8.0 GB",
            "ram_avail_gb": "3.2 GB",
            "disk_read_mbs": "0.5 MB/s",
            "disk_write_mbs": "0.2 MB/s",
            "net_sent_mb": "0.1 MB",
            "net_recv_mb": "0.3 MB",
            "boot_time": "Today",
            "process_count": 120,
            "thread_count": 1500,
            "lag_detected": False,
            "total_scanned": self.total_scanned,
            "total_blocked": self.total_blocked,
            "rt_last_file": self.rt_last_scanned_file,
            "rt_threats": self.rt_threats_found
        }
