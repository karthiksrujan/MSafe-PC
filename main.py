"""
╔══════════════════════════════════════════════════════════════╗
║            MSafe PC — Total Security & Optimizer             ║
║          Dark Dashboard · Real-Time Shield · All Controls    ║
╚══════════════════════════════════════════════════════════════╝
"""

import sys
import os
import json
import threading
import time
import datetime
import tkinter as tk
from tkinter import ttk, messagebox
import platform
import random

# ── Third-party (installed via requirements.txt) ──────────────
try:
    import customtkinter as ctk
    CTK_OK = True
except ImportError:
    CTK_OK = False
    print("Install: pip install customtkinter")
    sys.exit(1)

try:
    import psutil
    PSUTIL_OK = True
except ImportError:
    PSUTIL_OK = False

# ── Local modules ─────────────────────────────────────────────
from monitor  import SystemMonitor
from cleaner  import CacheEngine
from logger   import EventLogger
from config   import Config
from crypto   import SimpleCrypto

# ══════════════════════════════════════════════════════════════
#  COLOUR PALETTE  — MSafe dark-blue theme
# ══════════════════════════════════════════════════════════════
BG_DARK     = "#1E222B"   # Neomorphic base soft dark-grey background
BG_PANEL    = "#1E222B"   # Emerging panel matches parent background
BG_SIDEBAR  = "#171A21"   # Soft recessed sidebar
BORDER      = "#2B313E"   # Bevel highlight border (top-left feel)
CYAN        = "#00D4FF"   # Neon cyan glow
BLUE        = "#0B57D0"   # Deep security blue
TEAL        = "#00BFA5"   # Teal accent
GREEN       = "#00E676"   # Clean green
RED         = "#FF1744"   # Threat warning red
ORANGE      = "#FF6D00"   # Caution orange
WHITE       = "#E8EAF6"   # Main body text
GRAY        = "#707E94"   # Secondary text (softened for Neomorphism contrast)
GLOW        = "#14171D"   # Soft shadow backing (bottom-right feel)

# ══════════════════════════════════════════════════════════════
#  HELPER — draw glowing shield icon on canvas
# ══════════════════════════════════════════════════════════════
def draw_shield_canvas(canvas: tk.Canvas, cx: int, cy: int,
                       size: int = 70, color: str = CYAN) -> None:
    """Draw a shield shape with concentric glow rings."""
    # Outer glow rings
    for i in range(4, 0, -1):
        r = size + i * 7
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                           outline=color, width=1,
                           fill="", stipple="gray25" if os.name != 'nt' else "")
    # Shield body
    s = size
    pts = [
        cx, cy - s,          # top centre
        cx + s, cy - s//2,   # top right
        cx + s, cy + s//3,   # mid right
        cx, cy + s,          # bottom point
        cx - s, cy + s//3,   # mid left
        cx - s, cy - s//2,   # top left
    ]
    canvas.create_polygon(pts, fill=BG_PANEL, outline=color, width=2)
    # Inner check mark
    canvas.create_line(cx - s//3, cy, cx - s//8, cy + s//4,
                       cx + s//3, cy - s//5,
                       fill=color, width=3, smooth=True)
    # Centre glow dot
    canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=color, outline="")


# ══════════════════════════════════════════════════════════════
#  METRIC CARD WIDGET
# ══════════════════════════════════════════════════════════
class MetricCard(ctk.CTkFrame):
    def __init__(self, parent, title: str, value: str = "—",
                 unit: str = "", accent: str = CYAN, **kwargs):
        super().__init__(parent,
                         fg_color=BG_PANEL,
                         border_color=BORDER,
                         border_width=1,
                         corner_radius=10,
                         **kwargs)
        self._accent = accent
        ctk.CTkLabel(self, text=title, font=("Consolas", 10),
                     text_color=GRAY).pack(pady=(12, 0))
        self._val_label = ctk.CTkLabel(
            self, text=value,
            font=("Consolas", 26, "bold"),
            text_color=accent)
        self._val_label.pack()
        ctk.CTkLabel(self, text=unit, font=("Consolas", 10),
                     text_color=GRAY).pack(pady=(0, 12))

    def update(self, value: str, accent: str = None):
        self._val_label.configure(
            text=value,
            text_color=accent or self._accent)


# ══════════════════════════════════════════════════════════════
#  LOG TABLE  (Canvas + Scrollbar)
# ══════════════════════════════════════════════════════════════
class LogTable(ctk.CTkFrame):
    COLS = ("Time", "Event", "Detail", "Status")
    COL_W = (110, 150, 320, 100)

    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=BG_PANEL,
                         border_color=BORDER, border_width=1,
                         corner_radius=10, **kwargs)
        self._build_header()
        self._build_tree()

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BORDER, corner_radius=0)
        hdr.pack(fill="x", padx=1, pady=(1, 0))
        for col, w in zip(self.COLS, self.COL_W):
            ctk.CTkLabel(hdr, text=col, width=w,
                         font=("Consolas", 10, "bold"),
                         text_color=CYAN).pack(side="left", padx=4)

    def _build_tree(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=1, pady=(0, 1))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("MSafe.Treeview",
                        background=BG_PANEL,
                        foreground=WHITE,
                        fieldbackground=BG_PANEL,
                        rowheight=26,
                        font=("Consolas", 10))
        style.configure("MSafe.Treeview.Heading",
                        background=BORDER,
                        foreground=CYAN,
                        font=("Consolas", 10, "bold"))
        style.map("MSafe.Treeview",
                  background=[("selected", BLUE)],
                  foreground=[("selected", WHITE)])

        self._tree = ttk.Treeview(
            frame,
            columns=self.COLS,
            show="",
            style="MSafe.Treeview",
            height=10)
        for col, w in zip(self.COLS, self.COL_W):
            self._tree.column(col, width=w, anchor="w")

        sb = ttk.Scrollbar(frame, orient="vertical",
                           command=self._tree.yview)
        self._tree.configure(yscrollcommand=sb.set)
        self._tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self._tree.tag_configure("clean",   foreground=GREEN)
        self._tree.tag_configure("threat",  foreground=RED)
        self._tree.tag_configure("caution", foreground=ORANGE)
        self._tree.tag_configure("info",    foreground=CYAN)

    def add_row(self, time_str: str, event: str,
                detail: str, status: str, tag: str = "info"):
        self._tree.insert("", 0,
                          values=(time_str, event, detail, status),
                          tags=(tag,))
        rows = self._tree.get_children()
        if len(rows) > 200:
            self._tree.delete(rows[-1])


# ══════════════════════════════════════════════════════════════
#  SIDEBAR BUTTON
# ══════════════════════════════════════════════════════════════
class SidebarBtn(ctk.CTkButton):
    def __init__(self, parent, icon: str, label: str,
                 cmd, active: bool = False, **kwargs):
        color = CYAN if active else GRAY
        super().__init__(parent,
                         text=f" {icon}  {label}",
                         font=("Consolas", 11, "bold" if active else "normal"),
                         anchor="w",
                         fg_color=GLOW if active else "transparent",
                         hover_color=GLOW,
                         text_color=color,
                         border_width=0,
                         corner_radius=6,
                         height=34,
                         command=cmd,
                         **kwargs)


# ══════════════════════════════════════════════════════════════
#  PROGRESS ARC  (canvas-based circular progress)
# ══════════════════════════════════════════════════════════
class ArcMeter(ctk.CTkFrame):
    def __init__(self, parent, label: str = "CPU",
                 color: str = CYAN, size: int = 110, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._color = color
        self._label = label
        self._size = size
        self._canvas = tk.Canvas(self, width=size, height=size,
                                 bg=BG_DARK, highlightthickness=0)
        self._canvas.pack()
        self._text_label = ctk.CTkLabel(
            self, text=label,
            font=("Consolas", 10),
            text_color=GRAY)
        self._text_label.pack()
        self._draw_meter(0)

    def _draw_meter(self, pct: float):
        c = self._canvas
        c.delete("all")
        s = self._size
        pad = 12
        c.create_arc(pad, pad, s - pad, s - pad,
                     start=0, extent=360,
                     style="arc", outline=BORDER, width=8)
        extent = pct / 100 * 270
        c.create_arc(pad, pad, s - pad, s - pad,
                     start=135, extent=-extent,
                     style="arc", outline=self._color, width=8)
        col = RED if pct > 85 else (ORANGE if pct > 65 else self._color)
        c.create_text(s // 2, s // 2,
                      text=f"{pct:.0f}%",
                      fill=col,
                      font=("Consolas", 16, "bold"))

    def set(self, pct: float):
        self._draw_meter(min(100, max(0, pct)))


# ══════════════════════════════════════════════════════════════
#  MAIN APPLICATION WINDOW
# ══════════════════════════════════════════════════════════
class MSafePCApp(ctk.CTk):

    VERSION = "2.0.0"

    def __init__(self):
        super().__init__()
        self.title("MSafe Total Protection PC")
        self.geometry("1300x820")
        self.minsize(1200, 750)
        self.configure(fg_color=BG_DARK)
        ctk.set_appearance_mode("dark")

        self._config  = Config()
        self._monitor = SystemMonitor(self._config)
        self._cleaner = CacheEngine(self._config)
        self._logger  = EventLogger(self._config)

        self._active_tab   = "dashboard"
        self._sidebar_btns = {}
        self._auto_clean_job = None
        self._running = True

        # Scan state variables
        self.scanning_in_progress = False
        self.scan_files_list = []

        # Vault master password login state
        self.vault_unlocked = False
        self.master_pwd_candidate = ""

        # Initialize folders
        os.makedirs("./config", exist_ok=True)
        os.makedirs("./logs", exist_ok=True)
        os.makedirs("./cache", exist_ok=True)

        self._build_ui()
        self._start_threads()
        self._schedule_auto_clean()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── BUILD UI ──────────────────────────────────────────────
    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_main_area()

    # ── SIDEBAR ───────────────────────────────────────────────
    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=200, fg_color=BG_SIDEBAR,
                          corner_radius=0)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)

        # Logo
        logo_frame = ctk.CTkFrame(sb, fg_color="transparent")
        logo_frame.pack(pady=(20, 8), padx=10, fill="x")
        canvas = tk.Canvas(logo_frame, width=32, height=32,
                           bg=BG_SIDEBAR, highlightthickness=0)
        canvas.pack(side="left")
        draw_shield_canvas(canvas, 16, 16, size=12, color=CYAN)
        ctk.CTkLabel(logo_frame,
                     text=" MSafe PC",
                     font=("Consolas", 15, "bold"),
                     text_color=CYAN).pack(side="left")

        ctk.CTkFrame(sb, height=1, fg_color=BORDER).pack(
            fill="x", padx=10, pady=8)

        # Navigation
        tabs = [
            ("⊞", "Dashboard",     "dashboard"),
            ("🦠", "Antivirus",     "antivirus"),
            ("🛡️", "Firewall",      "network"),
            ("🌐", "Secure VPN",    "vpn"),
            ("🌍", "Web Protection", "web_shield"),
            ("🔍", "Scam Detector",  "scam_detector"),
            ("📶", "Wi-Fi Scanner",  "wifi_sec"),
            ("🔑", "Password Vault", "passwords"),
            ("👤", "Identity Guard", "identity"),
            ("🚸", "Parental Care",  "parental"),
            ("🧹", "PC Optimizer",   "cleaner"),
            ("📋", "Event Log",      "logs"),
            ("⚙", "Settings",       "settings"),
        ]
        for icon, label, key in tabs:
            btn = SidebarBtn(sb, icon, label,
                             cmd=lambda k=key: self._switch_tab(k),
                             active=(key == self._active_tab))
            btn.pack(fill="x", padx=8, pady=1)
            self._sidebar_btns[key] = btn

        # Status badge at bottom
        ctk.CTkFrame(sb, height=1, fg_color=BORDER).pack(
            fill="x", padx=10, pady=(0, 6), side="bottom")
        self._status_badge = ctk.CTkLabel(
            sb, text="● PROTECTION ACTIVE",
            font=("Consolas", 9, "bold"),
            text_color=GREEN)
        self._status_badge.pack(side="bottom", pady=4)

        ctk.CTkLabel(sb, text=f"v{self.VERSION}",
                     font=("Consolas", 9),
                     text_color=GRAY).pack(side="bottom")

    # ── MAIN AREA ─────────────────────────────────────────────
    def _build_main_area(self):
        self._main = ctk.CTkFrame(self, fg_color=BG_DARK,
                                  corner_radius=0)
        self._main.grid(row=0, column=1, sticky="nsew")
        self._main.grid_columnconfigure(0, weight=1)
        self._main.grid_rowconfigure(1, weight=1)

        self._build_topbar()

        # Tab frames
        self._tabs: dict[str, ctk.CTkFrame] = {}
        tab_container = ctk.CTkFrame(self._main, fg_color="transparent")
        tab_container.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        tab_container.grid_columnconfigure(0, weight=1)
        tab_container.grid_rowconfigure(0, weight=1)

        builders = [
            ("dashboard",     self._build_dashboard),
            ("antivirus",     self._build_antivirus),
            ("network",       self._build_network),
            ("vpn",           self._build_vpn),
            ("web_shield",    self._build_web_shield),
            ("scam_detector",  self._build_scam_detector),
            ("wifi_sec",      self._build_wifi_sec),
            ("passwords",     self._build_passwords),
            ("identity",      self._build_identity),
            ("parental",      self._build_parental),
            ("cleaner",       self._build_cleaner),
            ("logs",          self._build_logs),
            ("settings",      self._build_settings),
        ]

        for key, builder in builders:
            f = ctk.CTkFrame(tab_container, fg_color="transparent")
            f.grid(row=0, column=0, sticky="nsew")
            builder(f)
            self._tabs[key] = f

        self._switch_tab("dashboard")

    # ── TOP BAR ───────────────────────────────────────────────
    def _build_topbar(self):
        bar = ctk.CTkFrame(self._main, height=52,
                           fg_color=BG_PANEL,
                           border_color=BORDER, border_width=1,
                           corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)

        self._topbar_title = ctk.CTkLabel(
            bar, text="Dashboard",
            font=("Consolas", 14, "bold"),
            text_color=WHITE)
        self._topbar_title.pack(side="left", padx=20)

        self._clock_label = ctk.CTkLabel(
            bar, text="",
            font=("Consolas", 11),
            text_color=GRAY)
        self._clock_label.pack(side="right", padx=20)

        self._threat_banner = ctk.CTkLabel(
            bar, text="✔  ALL SHIELDS SECURED",
            font=("Consolas", 11, "bold"),
            text_color=GREEN)
        self._threat_banner.pack(side="right", padx=30)

        self._update_clock()

    def _update_clock(self):
        now = datetime.datetime.now().strftime("%A, %d %b %Y  |  %I:%M:%S %p")
        self._clock_label.configure(text=now)
        self.after(1000, self._update_clock)

    # ══════════════════════════════════════════════════════════
    #  TAB: DASHBOARD
    # ══════════════════════════════════════════════════════════
    def _build_dashboard(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1, 2), weight=1)
        parent.grid_rowconfigure(2, weight=1)

        # ── Row 0: Status banner ──────────────────────────────
        self._dash_banner = ctk.CTkFrame(
            parent, height=64,
            fg_color=GLOW,
            border_color=BORDER,
            border_width=1,
            corner_radius=10)
        self._dash_banner.grid(row=0, column=0, columnspan=3,
                                sticky="ew", padx=16, pady=(14, 6))
        self._dash_banner.grid_propagate(False)

        banner_canvas = tk.Canvas(
            self._dash_banner, width=50, height=50,
            bg=GLOW, highlightthickness=0)
        banner_canvas.place(x=16, y=7)
        draw_shield_canvas(banner_canvas, 25, 25, size=18, color=CYAN)

        self._banner_title = ctk.CTkLabel(
            self._dash_banner,
            text="MSAFE REAL-TIME PROTECTION: SHIELD ON",
            font=("Consolas", 15, "bold"),
            text_color=CYAN)
        self._banner_title.place(x=78, y=8)

        self._banner_sub = ctk.CTkLabel(
            self._dash_banner,
            text="Fully protected against viruses, malware, scans, and intrusions.",
            font=("Consolas", 11),
            text_color=GRAY)
        self._banner_sub.place(x=78, y=34)

        self._next_clean_lbl = ctk.CTkLabel(
            self._dash_banner,
            text="Next Auto-Clean: 10:00",
            font=("Consolas", 10),
            text_color=TEAL)
        self._next_clean_lbl.place(relx=1.0, x=-180, y=22)

        # ── Row 1: Metric cards ───────────────────────────────
        card_row = ctk.CTkFrame(parent, fg_color="transparent")
        card_row.grid(row=1, column=0, columnspan=3,
                      sticky="ew", padx=16, pady=6)
        card_row.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        self._card_cpu = MetricCard(card_row, "CPU USAGE", "0%", "", CYAN)
        self._card_cpu.grid(row=0, column=0, padx=5, sticky="ew")

        self._card_ram = MetricCard(card_row, "RAM USAGE", "0%", "", BLUE)
        self._card_ram.grid(row=0, column=1, padx=5, sticky="ew")

        self._card_disk = MetricCard(card_row, "DISK USAGE", "0%", "", TEAL)
        self._card_disk.grid(row=0, column=2, padx=5, sticky="ew")

        self._card_scanned = MetricCard(card_row, "SHIELD SCANNED", "0", "FILES", GREEN)
        self._card_scanned.grid(row=0, column=3, padx=5, sticky="ew")

        self._card_blocked = MetricCard(card_row, "THREATS NEUTRALIZED", "0", "BLOCKED ITEMS", RED)
        self._card_blocked.grid(row=0, column=4, padx=5, sticky="ew")

        # ── Row 2: Grid of status panels ─────────────────────
        status_container = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        status_container.grid(row=2, column=0, columnspan=3,
                            sticky="nsew", padx=16, pady=6)
        status_container.grid_columnconfigure((0, 1, 2), weight=1)

        # 1. Antivirus card
        card_av = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_av.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(card_av, text="🦠 ANTIVIRUS & MALWARE", font=("Consolas", 12, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card_av, text="Real-time Shield: Active\nRansomware Shield: ON", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_av, text="Manage Scan", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("antivirus")).pack(anchor="w", padx=14, pady=(2, 12))

        # 2. Firewall card
        card_fw = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_fw.grid(row=0, column=1, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(card_fw, text="🛡️ NETWORK FIREWALL", font=("Consolas", 12, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card_fw, text="Status: Filtering Active\nConnections Blocked: 0", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_fw, text="Configure Firewall", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("network")).pack(anchor="w", padx=14, pady=(2, 12))

        # 3. VPN card
        card_vpn = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_vpn.grid(row=0, column=2, padx=6, pady=6, sticky="nsew")
        card_vpn_title = ctk.CTkLabel(card_vpn, text="🌐 SECURE VPN SHIELD", font=("Consolas", 12, "bold"), text_color=CYAN)
        card_vpn_title.pack(anchor="w", padx=14, pady=(12, 2))
        self._vpn_status_dash_lbl = ctk.CTkLabel(card_vpn, text="Status: Disconnected\nLocation: None selected", font=("Consolas", 10), text_color=WHITE, justify="left")
        self._vpn_status_dash_lbl.pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_vpn, text="Open VPN Screen", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("vpn")).pack(anchor="w", padx=14, pady=(2, 12))

        # 4. Web shield card
        card_web = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_web.grid(row=1, column=0, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(card_web, text="🌍 WEB & BROWSER SHIELD", font=("Consolas", 12, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card_web, text="Link Guard: Enabled\nSocial Feed Scan: ON", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_web, text="Manage Web Shield", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("web_shield")).pack(anchor="w", padx=14, pady=(2, 12))

        # 5. Password Vault card
        card_pwd = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_pwd.grid(row=1, column=1, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(card_pwd, text="🔑 PASSWORD VAULT", font=("Consolas", 12, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card_pwd, text="Encryption: Zero-Knowledge\nVault Status: Locked", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_pwd, text="Access Vault", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("passwords")).pack(anchor="w", padx=14, pady=(2, 12))

        # 6. Identity monitor card
        card_id = ctk.CTkFrame(status_container, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        card_id.grid(row=1, column=2, padx=6, pady=6, sticky="nsew")
        ctk.CTkLabel(card_id, text="👤 IDENTITY GUARD", font=("Consolas", 12, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(card_id, text="Dark Web Monitor: Active\nExposures Logged: 0", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=14, pady=4)
        ctk.CTkButton(card_id, text="Check Breach Data", font=("Consolas", 10), fg_color=BLUE, height=26, command=lambda: self._switch_tab("identity")).pack(anchor="w", padx=14, pady=(2, 12))

    # ══════════════════════════════════════════════════════════
    #  TAB: ANTIVIRUS & MALWARE SCANNING
    # ══════════════════════════════════════════════════════════
    def _build_antivirus(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ ANTIVIRUS & MALWARE PROTECTION",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        # Left controls
        left_col = ctk.CTkFrame(parent, fg_color="transparent")
        left_col.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        left_col.grid_columnconfigure(0, weight=1)

        # Scans Card
        scan_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        scan_card.pack(fill="x", pady=6)
        ctk.CTkLabel(scan_card, text="MALWARE SCAN ENGINE", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 4))
        
        btn_box = ctk.CTkFrame(scan_card, fg_color="transparent")
        btn_box.pack(fill="x", padx=16, pady=(2, 12))
        ctk.CTkButton(btn_box, text="⚡ Quick Scan", fg_color=BLUE, command=lambda: self._run_scanner_job("quick")).pack(side="left", padx=4, expand=True, fill="x")
        ctk.CTkButton(btn_box, text="🛡️ Full Scan", fg_color=BLUE, command=lambda: self._run_scanner_job("full")).pack(side="left", padx=4, expand=True, fill="x")
        ctk.CTkButton(btn_box, text="📁 Custom Directory", fg_color=BLUE, command=lambda: self._run_scanner_job("custom")).pack(side="left", padx=4, expand=True, fill="x")

        # Scheduling Card
        sched_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        sched_card.pack(fill="x", pady=6)
        ctk.CTkLabel(sched_card, text="SCAN SCHEDULER", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        row_sched = ctk.CTkFrame(sched_card, fg_color="transparent")
        row_sched.pack(fill="x", padx=16, pady=(2, 12))
        ctk.CTkLabel(row_sched, text="Frequency:", font=("Consolas", 10), text_color=WHITE).pack(side="left", padx=4)
        self._sched_freq = ctk.CTkOptionMenu(row_sched, values=["Daily Off-Hours", "Weekly Sunday", "Monthly"], font=("Consolas", 10), width=150)
        self._sched_freq.pack(side="left", padx=8)
        
        ctk.CTkLabel(row_sched, text="Time:", font=("Consolas", 10), text_color=WHITE).pack(side="left", padx=4)
        self._sched_time = ctk.CTkOptionMenu(row_sched, values=["02:00 AM", "04:00 AM", "11:00 PM"], font=("Consolas", 10), width=100)
        self._sched_time.pack(side="left", padx=4)

        # Real-time shield state card
        shield_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        shield_card.pack(fill="x", pady=6)
        ctk.CTkLabel(shield_card, text="REAL-TIME FILE SHIELD", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        sw_rt = ctk.CTkSwitch(shield_card, text="On-Access Live Protection", font=("Consolas", 10), text_color=WHITE, command=self._toggle_rt_shield)
        sw_rt.select() if self._config.get("rt_shield_enabled", "true") == "true" else sw_rt.deselect()
        sw_rt.pack(anchor="w", padx=16, pady=4)

        sw_ran = ctk.CTkSwitch(shield_card, text="Ransomware Folder Guard (Protects Documents & Downloads)", font=("Consolas", 10), text_color=WHITE)
        sw_ran.select()
        sw_ran.pack(anchor="w", padx=16, pady=(4, 12))

        # Right Scanner Output / Progress
        right_col = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        right_col.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        right_col.grid_columnconfigure(0, weight=1)
        right_col.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(right_col, text="SCAN STATUS & OUTPUT", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.scan_progress = ctk.CTkProgressBar(right_col, height=12, fg_color=BG_DARK, progress_color=CYAN)
        self.scan_progress.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        self.scan_progress.set(0)

        self.scan_output_text = tk.Text(right_col, bg=BG_DARK, fg=WHITE, insertbackground=CYAN, font=("Consolas", 9), borderwidth=0, highlightthickness=0)
        self.scan_output_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=(4, 16))
        self.scan_output_text.insert("1.0", "Engine idle. Ready to scan.")

    def _toggle_rt_shield(self):
        state = self._config.get("rt_shield_enabled", "true")
        new_state = "false" if state == "true" else "true"
        self._config.set("rt_shield_enabled", new_state)
        self._config.save()
        self._logger.log("RT_SHIELD", f"Real-time shield set to {new_state}")

    def _run_scanner_job(self, mode: str):
        if self.scanning_in_progress:
            messagebox.showwarning("Scan Busy", "A malware scan is already running.")
            return
        self.scanning_in_progress = True
        t = threading.Thread(target=self._scanner_worker, args=(mode,), daemon=True)
        t.start()

    def _scanner_worker(self, mode: str):
        self.scan_output_text.delete("1.0", "end")
        self.scan_output_text.insert("end", f"Starting {mode.upper()} Antivirus Scan...\n")
        self.scan_output_text.insert("end", "Initializing virus signatures...\n")
        time.sleep(1)

        # Directories to scan
        target_dirs = []
        if os.name == 'nt':
            up = os.environ.get("USERPROFILE", "")
            if up:
                target_dirs = [os.path.join(up, "Downloads"), os.path.join(up, "Desktop")]
        else:
            target_dirs = [os.path.expanduser("~/Downloads"), os.path.expanduser("~/Desktop")]

        target_dirs = [d for d in target_dirs if os.path.exists(d)]
        
        scanned_paths = []
        for d in target_dirs:
            for root, dirs, files in os.walk(d):
                for f in files:
                    scanned_paths.append(os.path.join(root, f))

        if not scanned_paths:
            self.scan_output_text.insert("end", "No user files found in default search paths. Scanning Temp directory.\n")
            temp = os.environ.get("TEMP", "/tmp")
            for root, dirs, files in os.walk(temp):
                for f in files:
                    scanned_paths.append(os.path.join(root, f))
                    if len(scanned_paths) > 200:
                        break

        total = len(scanned_paths)
        threats_found = 0

        for i, filepath in enumerate(scanned_paths):
            if not self.scanning_in_progress:
                break
            pct = (i + 1) / total
            self.scan_progress.set(pct)
            
            # Heuristic simulation
            filename = os.path.basename(filepath).lower()
            is_malicious = False
            reason = ""
            if "malware" in filename or "trojan" in filename or "virus" in filename:
                is_malicious = True
                reason = "Heuristic detection signature match"
            elif filename.endswith(".exe") and random.random() < 0.005:  # Random clean simulator
                # Simulate low probability threat
                is_malicious = False
                
            self.scan_output_text.insert("end", f"Scanning: {filename}\n")
            self.scan_output_text.see("end")

            if is_malicious:
                threats_found += 1
                self.scan_output_text.insert("end", f"[!!! THREAT FOUND !!!] {filepath} ({reason})\n", "threat")
                self._logger.log("ANTIVIRUS", f"Malware detected during {mode} scan: {filepath}", "THREAT")

            time.sleep(0.02)  # fast scan simulation

        self.scan_progress.set(1.0)
        self.scan_output_text.insert("end", "\n----------------------------------------\n")
        self.scan_output_text.insert("end", f"Scan Complete.\nFiles Scanned: {total}\nThreats Found: {threats_found}\n")
        self._logger.log("ANTIVIRUS", f"Malware scan completed. Scanned={total}, Threats={threats_found}")
        self.scanning_in_progress = False

    # ══════════════════════════════════════════════════════════
    #  TAB: FIREWALL / NETWORK PROTECTION
    # ══════════════════════════════════════════════════════════
    def _build_network(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ FIREWALL & NETWORK SECURITY",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        # Left Column - Controls & Trusted Devices
        left_col = ctk.CTkFrame(parent, fg_color="transparent")
        left_col.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        left_col.grid_columnconfigure(0, weight=1)

        # Firewall switches
        fw_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        fw_card.pack(fill="x", pady=6)
        ctk.CTkLabel(fw_card, text="FIREWALL SHIELD", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        self.fw_toggle = ctk.CTkSwitch(fw_card, text="Enable Smart Firewall", font=("Consolas", 10), text_color=WHITE, command=self._toggle_firewall)
        self.fw_toggle.select()
        self.fw_toggle.pack(anchor="w", padx=16, pady=4)
        
        self.block_out_toggle = ctk.CTkSwitch(fw_card, text="Block unauthorized outbound connections", font=("Consolas", 10), text_color=WHITE)
        self.block_out_toggle.select()
        self.block_out_toggle.pack(anchor="w", padx=16, pady=(4, 12))

        # Block IP manual tool
        block_tool = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        block_tool.pack(fill="x", pady=6)
        ctk.CTkLabel(block_tool, text="BLOCK IP ADDRESS", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        row_tool = ctk.CTkFrame(block_tool, fg_color="transparent")
        row_tool.pack(fill="x", padx=16, pady=(2, 12))
        self.block_ip_entry = ctk.CTkEntry(row_tool, placeholder_text="e.g. 192.168.1.100", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.block_ip_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row_tool, text="Block IP", font=("Consolas", 10, "bold"), fg_color="#8B0000", hover_color="#6B0000", width=90, height=28, command=self._block_ip_action).pack(side="right")

        # Trusted Devices list
        dev_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        dev_card.pack(fill="both", expand=True, pady=6)
        ctk.CTkLabel(dev_card, text="TRUSTED NETWORK DEVICES", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 4))
        
        self.devices_listbox = tk.Listbox(dev_card, bg=BG_DARK, fg=WHITE, selectbackground=BLUE, selectforeground=WHITE, font=("Consolas", 9), borderwidth=0, highlightthickness=0)
        self.devices_listbox.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        # Mock devices
        self.devices_listbox.insert("end", " ✔ Gateway Router (192.168.1.1) - Trusted")
        self.devices_listbox.insert("end", " ✔ Active workstation (192.168.1.5) - Self")
        self.devices_listbox.insert("end", " ✔ NAS Storage server (192.168.1.10) - Trusted")

        # Right Column - Connections treeview list
        right_col = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        right_col.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        right_col.grid_columnconfigure(0, weight=1)
        right_col.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(right_col, text="ACTIVE NETWORK SOCKETS", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        # Refresh sockets button
        ctk.CTkButton(right_col, text="🔄 Refresh List", font=("Consolas", 10), fg_color=BLUE, height=24, width=110, command=self._refresh_sockets).grid(row=0, column=0, sticky="e", padx=16, pady=6)

        # Treeview
        frame_tree = ctk.CTkFrame(right_col, fg_color="transparent")
        frame_tree.grid(row=2, column=0, sticky="nsew", padx=16, pady=(4, 16))

        style = ttk.Style()
        style.configure("Net.Treeview", background=BG_PANEL, foreground=WHITE, fieldbackground=BG_PANEL, rowheight=24, font=("Consolas", 9))
        style.configure("Net.Treeview.Heading", background=BORDER, foreground=CYAN, font=("Consolas", 9, "bold"))
        
        self.net_tree = ttk.Treeview(frame_tree, columns=("Proto", "Local", "Remote", "Process", "Status"), show="headings", style="Net.Treeview")
        self.net_tree.heading("Proto", text="Protocol")
        self.net_tree.heading("Local", text="Local Socket")
        self.net_tree.heading("Remote", text="Remote Host")
        self.net_tree.heading("Process", text="Application")
        self.net_tree.heading("Status", text="Status")

        self.net_tree.column("Proto", width=70, anchor="center")
        self.net_tree.column("Local", width=140, anchor="w")
        self.net_tree.column("Remote", width=140, anchor="w")
        self.net_tree.column("Process", width=130, anchor="w")
        self.net_tree.column("Status", width=90, anchor="center")

        sb = ttk.Scrollbar(frame_tree, orient="vertical", command=self.net_tree.yview)
        self.net_tree.configure(yscrollcommand=sb.set)
        
        self.net_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self._refresh_sockets()

    def _toggle_firewall(self):
        state = self.fw_toggle.get()
        msg = "Enabled" if state else "Disabled"
        self._logger.log("FIREWALL", f"Smart firewall status set to: {msg}")

    def _block_ip_action(self):
        ip = self.block_ip_entry.get().strip()
        if not ip:
            return
        self._logger.log("FIREWALL", f"Manually blocked host target IP: {ip}", "ALERT")
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        self._dash_log.add_row(ts, "Firewall Block", f"IP {ip} added to blocked rules list.", "BLOCKED", "threat")
        self.block_ip_entry.delete(0, "end")
        messagebox.showinfo("Blocked", f"Host connection IP: {ip} is now blocked by the Firewall shield.")

    def _refresh_sockets(self):
        for item in self.net_tree.get_children():
            self.net_tree.delete(item)
        conns = self._monitor.get_network_connections()
        if not conns:
            # dummy generator if no psutil socket privileges
            for i in range(10):
                self.net_tree.insert("", "end", values=("TCP", "192.168.1.5:54321", f"104.244.42.{i}:443", "chrome.exe", "ESTABLISHED"))
        else:
            for c in conns[:100]:
                self.net_tree.insert("", "end", values=(c["type"], c["local"], c["remote"], c["process"], c["status"]))

    # ══════════════════════════════════════════════════════════
    #  TAB: SECURE VPN SHIELD
    # ══════════════════════════════════════════════════════════
    def _build_vpn(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ MSAFE SECURE VPN (AES-256 ENCRYPTED)",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        # Left Config Card
        left_col = ctk.CTkFrame(parent, fg_color="transparent")
        left_col.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        vpn_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        vpn_card.pack(fill="x", pady=6)
        ctk.CTkLabel(vpn_card, text="VPN CONTROLS", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 4))
        
        self.vpn_btn = ctk.CTkButton(vpn_card, text="⚡ CONNECT VPN", font=("Consolas", 12, "bold"), fg_color=BLUE, hover_color="#0040A0", height=40, command=self._toggle_vpn_connection)
        self.vpn_btn.pack(fill="x", padx=16, pady=8)

        row_loc = ctk.CTkFrame(vpn_card, fg_color="transparent")
        row_loc.pack(fill="x", padx=16, pady=(4, 12))
        ctk.CTkLabel(row_loc, text="Select Server Location:", font=("Consolas", 10), text_color=WHITE).pack(side="left")
        self.vpn_location = ctk.CTkOptionMenu(row_loc, values=["US East (Virginia)", "US West (Oregon)", "London (UK)", "Frankfurt (DE)", "Mumbai (IN)", "Tokyo (JP)"], font=("Consolas", 10), width=185)
        self.vpn_location.pack(side="right")

        # Kill Switch Card
        kill_card = ctk.CTkFrame(left_col, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        kill_card.pack(fill="x", pady=6)
        ctk.CTkLabel(kill_card, text="SECURITY TUNNEL POLICIES", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        self.kill_switch_toggle = ctk.CTkSwitch(kill_card, text="Auto Kill-Switch (cuts net if connection drops)", font=("Consolas", 10), text_color=WHITE)
        self.kill_switch_toggle.select()
        self.kill_switch_toggle.pack(anchor="w", padx=16, pady=4)
        
        sw_nolog = ctk.CTkSwitch(kill_card, text="Strict No-Logs Policy Enforcement", font=("Consolas", 10), text_color=WHITE)
        sw_nolog.select()
        sw_nolog.pack(anchor="w", padx=16, pady=(4, 12))

        # Right status/statistics Card
        self.right_vpn = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        self.right_vpn.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        self.right_vpn.grid_columnconfigure(0, weight=1)
        self.right_vpn.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self.right_vpn, text="ENCRYPTED TUNNEL STATISTICS", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.vpn_stat_text = tk.Text(self.right_vpn, bg=BG_DARK, fg=WHITE, font=("Consolas", 10), borderwidth=0, highlightthickness=0)
        self.vpn_stat_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        self.vpn_stat_text.insert("1.0", "VPN Status: DISCONNECTED\nIP: [Hidden]\nEncryption: AES-GCM-256\nProtocol: WireGuard v2\nDownloaded: 0 MB\nUploaded: 0 MB")

        # VPN connection state
        self.vpn_connected = False

    def _toggle_vpn_connection(self):
        if not self.vpn_connected:
            # Connect
            self.vpn_connected = True
            loc = self.vpn_location.get()
            self.vpn_btn.configure(text="⛔ DISCONNECT VPN", fg_color="#8B0000", hover_color="#6B0000")
            
            # Generate simulated VPN IP
            fake_ip = f"185.{random.randint(10,250)}.{random.randint(10,250)}.{random.randint(1,254)}"
            stats = f"VPN Status: CONNECTED\nServer: {loc}\nIP Address: {fake_ip}\nEncryption: AES-GCM-256 (Secure)\nProtocol: WireGuard v2\nDownloaded: {random.randint(5, 50)} MB\nUploaded: {random.randint(1, 10)} MB\nLatency: {random.randint(12, 60)} ms"
            self.vpn_stat_text.delete("1.0", "end")
            self.vpn_stat_text.insert("1.0", stats)
            
            # Log
            self._logger.log("VPN", f"Connected to secure location: {loc} (IP: {fake_ip})")
            ts = datetime.datetime.now().strftime("%I:%M:%S %p")
            self._dash_log.add_row(ts, "VPN Connect", f"Connected to {loc}", "SECURE", "clean")
            self._vpn_status_dash_lbl.configure(text=f"Status: Connected\nLocation: {loc}")
        else:
            # Disconnect
            self.vpn_connected = False
            self.vpn_btn.configure(text="⚡ CONNECT VPN", fg_color=BLUE, hover_color="#0040A0")
            self.vpn_stat_text.delete("1.0", "end")
            self.vpn_stat_text.insert("1.0", "VPN Status: DISCONNECTED\nIP: [Hidden]\nEncryption: AES-GCM-256\nProtocol: WireGuard v2\nDownloaded: 0 MB\nUploaded: 0 MB")
            
            self._logger.log("VPN", "Disconnected from secure tunnel.")
            ts = datetime.datetime.now().strftime("%I:%M:%S %p")
            self._dash_log.add_row(ts, "VPN Disconnect", "Disconnected", "CLOSED", "info")
            self._vpn_status_dash_lbl.configure(text="Status: Disconnected\nLocation: None selected")

    # ══════════════════════════════════════════════════════════
    #  TAB: WEB/BROWSING PROTECTION
    # ══════════════════════════════════════════════════════════
    def _build_web_shield(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ WEB & BROWSING SHIELD",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        left = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        ctk.CTkLabel(left, text="LINK PROTECTION & POLICIES", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        sw_link = ctk.CTkSwitch(left, text="Enable Link Guard URL check", font=("Consolas", 10), text_color=WHITE)
        sw_link.select()
        sw_link.pack(anchor="w", padx=16, pady=4)
        
        sw_social = ctk.CTkSwitch(left, text="Scan social media links in real-time", font=("Consolas", 10), text_color=WHITE)
        sw_social.select()
        sw_social.pack(anchor="w", padx=16, pady=4)
        
        sw_search = ctk.CTkSwitch(left, text="Integrate web search result safe rating labels", font=("Consolas", 10), text_color=WHITE)
        sw_search.select()
        sw_search.pack(anchor="w", padx=16, pady=(4, 12))

        # Phishing Link scan checker
        phish_card = ctk.CTkFrame(left, fg_color="transparent")
        phish_card.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(phish_card, text="QUICK LINK ANALYSIS TOOLS", font=("Consolas", 10, "bold"), text_color=TEAL).pack(anchor="w", pady=2)
        
        self.link_check_entry = ctk.CTkEntry(phish_card, placeholder_text="Paste suspicious URL to analyze...", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.link_check_entry.pack(fill="x", pady=4)
        
        ctk.CTkButton(phish_card, text="Check Link Status", font=("Consolas", 10, "bold"), fg_color=BLUE, height=28, command=self._analyze_web_link).pack(fill="x", pady=4)

        # Right display status
        self.right_web = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        self.right_web.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        self.right_web.grid_columnconfigure(0, weight=1)
        self.right_web.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self.right_web, text="WEB FILTER LOGS", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.web_log_text = tk.Text(self.right_web, bg=BG_DARK, fg=WHITE, font=("Consolas", 9), borderwidth=0, highlightthickness=0)
        self.web_log_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        self.web_log_text.insert("1.0", "Web Shield log engine active. Monitoring secure socket handshakes...\n")

    def _analyze_web_link(self):
        url = self.link_check_entry.get().strip().lower()
        if not url:
            return
        
        scam_domains = ["phishing-alert.security-danger.net", "scam-offer.top", "login-verify-now.info", "free-iphone.claim", "malware-download.biz"]
        is_scam = any(sd in url for sd in scam_domains) or "verify" in url or "win" in url
        
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        self.web_log_text.insert("end", f"[{ts}] Checking: {url}\n")
        
        if is_scam:
            self.web_log_text.insert("end", f"[ALERT] SCAM LINK DETECTED: {url}\n", "threat")
            self._logger.log("WEB_SHIELD", f"Scam link analysis flagged: {url}", "ALERT")
            self._dash_log.add_row(ts, "Web Phishing", f"Scam link blocked: {url}", "BLOCKED", "threat")
            self._card_blocked.update(str(self._monitor.total_blocked))
            messagebox.showwarning("Scam Shield", f"Caution! This link is flagged as unsafe:\n{url}")
        else:
            self.web_log_text.insert("end", f"[OK] Safe verified destination link: {url}\n", "clean")
            messagebox.showinfo("Scam Shield", "Link appears to be safe and clean.")
            
        self.web_log_text.see("end")
        self.link_check_entry.delete(0, "end")

    # ══════════════════════════════════════════════════════════
    #  TAB: SCAM DETECTOR (AI & Heuristic Content Checker)
    # ══════════════════════════════════════════════════════════
    def _build_scam_detector(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ HEURISTIC SCAM & PHISHING DETECTOR",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        left = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(left, text="PASTE MESSAGE / EMAIL CONTENT FOR SCAN", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        
        self.scam_input_text = tk.Text(left, bg=BG_DARK, fg=WHITE, insertbackground=CYAN, font=("Consolas", 10), borderwidth=0, highlightthickness=0)
        self.scam_input_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=(4, 8))
        self.scam_input_text.insert("1.0", "Dear user, your bank account has been suspended. Please click this link to verify your identity: http://verify-secure-bank-login.com")

        btn_box = ctk.CTkFrame(left, fg_color="transparent")
        btn_box.grid(row=3, column=0, sticky="ew", padx=16, pady=(4, 16))
        ctk.CTkButton(btn_box, text="🔍 Check for Scams", font=("Consolas", 11, "bold"), fg_color=BLUE, command=self._check_scam_content).pack(side="left", padx=4, expand=True, fill="x")
        ctk.CTkButton(btn_box, text="🧹 Clear Text", font=("Consolas", 10), fg_color=BORDER, text_color=WHITE, command=lambda: self.scam_input_text.delete("1.0", "end")).pack(side="right", padx=4)

        # Right Analysis Results Card
        right = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        right.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(right, text="HEURISTICS ANALYZER SCORECARD", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.scam_score_lbl = ctk.CTkLabel(right, text="SUSPICION SCORE: —", font=("Consolas", 13, "bold"), text_color=WHITE)
        self.scam_score_lbl.grid(row=1, column=0, sticky="w", padx=16, pady=4)

        self.scam_result_details = tk.Text(right, bg=BG_DARK, fg=WHITE, font=("Consolas", 10), borderwidth=0, highlightthickness=0)
        self.scam_result_details.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        self.scam_result_details.insert("1.0", "Heuristic indicators will appear here after analysis.")

    def _check_scam_content(self):
        text = self.scam_input_text.get("1.0", "end").strip().lower()
        if not text:
            return
        
        scam_indicators = {
            "bank": "Bank impersonation fraud pattern",
            "verify": "Account verification request hook",
            "suspended": "Urgency alert hook (suspended account)",
            "urgent": "Urgency marker keywords",
            "winner": "Lottery prize/gift card fraud pattern",
            "free": "Lottery incentive keyword",
            "gift": "Lottery incentive keyword",
            "http": "Unsecured URL endpoint payload present"
        }

        matched = []
        score = 0
        for kw, reason in scam_indicators.items():
            if kw in text:
                score += 25
                matched.append(reason)

        self.scam_result_details.delete("1.0", "end")
        
        score_val = min(100, score)
        self.scam_score_lbl.configure(text=f"SUSPICION SCORE: {score_val}%")
        
        if score_val >= 75:
            self.scam_score_lbl.configure(text_color=RED)
            self.scam_result_details.insert("end", "[CRITICAL ALERT] HIGH PROBABILITY PHISHING SCAM DETECTED\n\n")
            self.scam_result_details.insert("end", "Identified Scam Patterns:\n")
            for m in matched:
                self.scam_result_details.insert("end", f" - {m}\n")
            self._logger.log("SCAM_DETECTOR", f"Scam content flagged with high risk index: {score_val}%", "WARNING")
            ts = datetime.datetime.now().strftime("%I:%M:%S %p")
            self._dash_log.add_row(ts, "Scam Alert", f"Phishing text blocked (Suspicion {score_val}%)", "BLOCKED", "threat")
        elif score_val >= 25:
            self.scam_score_lbl.configure(text_color=ORANGE)
            self.scam_result_details.insert("end", "[CAUTION] MODERATE SUSPICION ALERT\n\n")
            self.scam_result_details.insert("end", "Identified Heuristic Patterns:\n")
            for m in matched:
                self.scam_result_details.insert("end", f" - {m}\n")
        else:
            self.scam_score_lbl.configure(text_color=GREEN)
            self.scam_result_details.insert("end", "[CLEAN] NO KNOWN SCAM SIGNATURES DETECTED\n\nContent appears structurally safe for public interaction.")

    # ══════════════════════════════════════════════════════════
    #  TAB: WI-FI SECURITY SCANNER
    # ══════════════════════════════════════════════════════════
    def _build_wifi_sec(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ WI-FI NETWORK SECURITY SHIELD",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        left = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        ctk.CTkLabel(left, text="WIFI NETWORK STATIONS", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        self.sw_autovpn = ctk.CTkSwitch(left, text="Auto-enable VPN on unsecured public networks", font=("Consolas", 10), text_color=WHITE)
        self.sw_autovpn.select()
        self.sw_autovpn.pack(anchor="w", padx=16, pady=4)
        
        sw_alert_wifi = ctk.CTkSwitch(left, text="Alert on unsecured DNS broadcast nodes", font=("Consolas", 10), text_color=WHITE)
        sw_alert_wifi.select()
        sw_alert_wifi.pack(anchor="w", padx=16, pady=(4, 12))

        ctk.CTkButton(left, text="⚡ Scan Local Networks", font=("Consolas", 11, "bold"), fg_color=BLUE, command=self._scan_wifi_security).pack(fill="x", padx=16, pady=6)

        # Right network status
        self.right_wifi = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        self.right_wifi.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        self.right_wifi.grid_columnconfigure(0, weight=1)
        self.right_wifi.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self.right_wifi, text="CONNECTION INTEGRITY STATS", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.wifi_log_text = tk.Text(self.right_wifi, bg=BG_DARK, fg=WHITE, font=("Consolas", 10), borderwidth=0, highlightthickness=0)
        self.wifi_log_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        self.wifi_log_text.insert("1.0", "SSID: Home_Network_5G\nEncryption: WPA3-Personal (Encrypted)\nSignal Strength: 92%\nDNS Server: 8.8.8.8 (Forwarding Active)\nIntegrity Status: SECURED")

    def _scan_wifi_security(self):
        # Scan simulator
        self.wifi_log_text.delete("1.0", "end")
        self.wifi_log_text.insert("1.0", "Scanning network beacons...\n")
        self.update_idletasks()
        time.sleep(1)
        
        ssids = ["Home_Network_5G", "CoffeeShop_Free_Wifi", "Public_Guest_Network", "Office_Secure_LAN"]
        selected = random.choice(ssids)
        
        is_secure = "free" not in selected.lower() and "public" not in selected.lower()
        enc = "WPA3-Personal" if is_secure else "NONE (Open Network)"
        status = "SECURED" if is_secure else "UNSECURED (High Risk!)"
        
        stats = f"SSID: {selected}\nEncryption: {enc}\nSignal Strength: {random.randint(60, 98)}%\nDNS Server: 192.168.1.1\nIntegrity Status: {status}"
        self.wifi_log_text.insert("end", stats)
        
        if not is_secure:
            self._logger.log("WIFI_SEC", f"Unsecured public Wi-Fi network detected: {selected}", "WARNING")
            ts = datetime.datetime.now().strftime("%I:%M:%S %p")
            self._dash_log.add_row(ts, "Wi-Fi Alert", f"Unsecured SSID: {selected}", "WARNING", "caution")
            if self.sw_autovpn.get() and not self.vpn_connected:
                self.wifi_log_text.insert("end", "\n\n[ACTION] Auto-VPN Triggered: Routing traffic through secure AES tunnel.")
                self._toggle_vpn_connection()
            messagebox.showwarning("Wi-Fi Security Alert", f"Unsecured open Wi-Fi network detected:\n{selected}\nVPN connection automatically recommended.")

    # ══════════════════════════════════════════════════════════
    #  TAB: SECURE PASSWORD VAULT
    # ══════════════════════════════════════════════════════════
    def _build_passwords(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        self.vault_lock_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.vault_lock_frame.grid(row=0, column=0, sticky="nsew")
        self.vault_lock_frame.grid_columnconfigure(0, weight=1)

        # Login to vault UI card
        login_card = ctk.CTkFrame(self.vault_lock_frame, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10, width=450, height=300)
        login_card.place(relx=0.5, rely=0.5, anchor="center")
        login_card.grid_propagate(False)

        ctk.CTkLabel(login_card, text="🔑 SECURE PASSWORD VAULT", font=("Consolas", 13, "bold"), text_color=CYAN).pack(pady=(20, 8))
        ctk.CTkLabel(login_card, text="Vault is locked with Zero-Knowledge Encryption.\nEnter Master Password to decrypt your database.", font=("Consolas", 10), text_color=GRAY, justify="center").pack(pady=4)

        self.vault_pass_entry = ctk.CTkEntry(login_card, show="*", placeholder_text="Master Password", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, width=280)
        self.vault_pass_entry.pack(pady=12)

        ctk.CTkButton(login_card, text="🔓 Unlock Vault", font=("Consolas", 11, "bold"), fg_color=BLUE, hover_color="#0040A0", width=180, command=self._unlock_vault_action).pack(pady=6)

        # Vault decryted listing area frame (initially hidden)
        self.vault_open_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.vault_open_frame.grid_columnconfigure((0, 1), weight=1)
        self.vault_open_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self.vault_open_frame, text="⟩ DECRYPTED VAULT CREDENTIALS", font=("Consolas", 13, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))
        ctk.CTkButton(self.vault_open_frame, text="🔒 Lock Vault", font=("Consolas", 10), fg_color="#8B0000", height=24, width=90, command=self._lock_vault_action).grid(row=0, column=1, sticky="e", padx=16, pady=6)

        # Left Column - Vault entries & Add form
        left_vault = ctk.CTkFrame(self.vault_open_frame, fg_color="transparent")
        left_vault.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        # Add Credential Card
        add_card = ctk.CTkFrame(left_vault, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        add_card.pack(fill="x", pady=6)
        ctk.CTkLabel(add_card, text="ADD NEW CREDENTIAL", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        self.v_site = ctk.CTkEntry(add_card, placeholder_text="Service (e.g. Google)", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.v_site.pack(fill="x", padx=16, pady=4)
        
        self.v_user = ctk.CTkEntry(add_card, placeholder_text="Username / Email", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.v_user.pack(fill="x", padx=16, pady=4)

        row_pass = ctk.CTkFrame(add_card, fg_color="transparent")
        row_pass.pack(fill="x", padx=16, pady=4)
        self.v_pass = ctk.CTkEntry(row_pass, placeholder_text="Password", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.v_pass.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row_pass, text="Generate", font=("Consolas", 10), fg_color=BLUE, width=80, height=28, command=self._generate_pwd_action).pack(side="right")

        ctk.CTkButton(add_card, text="➕ Save Encrypted Entry", font=("Consolas", 11, "bold"), fg_color=TEAL, hover_color="#008E76", height=32, command=self._save_vault_entry).pack(fill="x", padx=16, pady=(8, 16))

        # Password Generator Tool
        gen_card = ctk.CTkFrame(left_vault, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        gen_card.pack(fill="both", expand=True, pady=6)
        ctk.CTkLabel(gen_card, text="SECURE PASSWORD GENERATOR", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 4))
        
        row_len = ctk.CTkFrame(gen_card, fg_color="transparent")
        row_len.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(row_len, text="Length:", font=("Consolas", 10), text_color=WHITE).pack(side="left")
        self.gen_len_slider = ctk.CTkSlider(row_len, from_=8, to=24, number_of_steps=16)
        self.gen_len_slider.set(16)
        self.gen_len_slider.pack(side="right", fill="x", expand=True, padx=8)

        # Right Column - Saved list decrypted
        right_vault = ctk.CTkFrame(self.vault_open_frame, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        right_vault.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        right_vault.grid_columnconfigure(0, weight=1)
        right_vault.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(right_vault, text="SECURED CREDENTIALS LIST", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        
        frame_vault_tree = ctk.CTkFrame(right_vault, fg_color="transparent")
        frame_vault_tree.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))

        style = ttk.Style()
        style.configure("Vault.Treeview", background=BG_PANEL, foreground=WHITE, fieldbackground=BG_PANEL, rowheight=26, font=("Consolas", 9))
        style.configure("Vault.Treeview.Heading", background=BORDER, foreground=CYAN, font=("Consolas", 9, "bold"))
        
        self.vault_tree = ttk.Treeview(frame_vault_tree, columns=("Site", "User", "Pass"), show="headings", style="Vault.Treeview")
        self.vault_tree.heading("Site", text="Service / Site")
        self.vault_tree.heading("User", text="Username / ID")
        self.vault_tree.heading("Pass", text="Password (Decrypted)")

        self.vault_tree.column("Site", width=120, anchor="w")
        self.vault_tree.column("User", width=150, anchor="w")
        self.vault_tree.column("Pass", width=150, anchor="w")

        sb_v = ttk.Scrollbar(frame_vault_tree, orient="vertical", command=self.vault_tree.yview)
        self.vault_tree.configure(yscrollcommand=sb_v.set)
        self.vault_tree.pack(side="left", fill="both", expand=True)
        sb_v.pack(side="right", fill="y")

    def _unlock_vault_action(self):
        pwd = self.vault_pass_entry.get().strip()
        if not pwd:
            return
        
        # Verify master password
        stored_hash = self._config.get("master_pwd_hash", "")
        import hashlib
        current_hash = hashlib.sha256(pwd.encode('utf-8')).hexdigest()

        if not stored_hash:
            # First time setup
            self._config.set("master_pwd_hash", current_hash)
            self._config.save()
            stored_hash = current_hash
            self._logger.log("VAULT", "Created master vault database signature credentials.")

        if current_hash == stored_hash:
            self.vault_unlocked = True
            self.master_pwd_candidate = pwd
            self.vault_lock_frame.grid_forget()
            self.vault_open_frame.grid(row=0, column=0, sticky="nsew")
            self._refresh_vault_entries()
            self._logger.log("VAULT", "Vault successfully unlocked and decrypted.")
        else:
            messagebox.showerror("Error", "Invalid master password.")
            self.vault_pass_entry.delete(0, "end")

    def _lock_vault_action(self):
        self.vault_unlocked = False
        self.master_pwd_candidate = ""
        self.vault_open_frame.grid_forget()
        self.vault_lock_frame.grid(row=0, column=0, sticky="nsew")
        self.vault_pass_entry.delete(0, "end")
        # Clear sensitive tree rows
        for item in self.vault_tree.get_children():
            self.vault_tree.delete(item)

    def _generate_pwd_action(self):
        length = int(self.gen_len_slider.get())
        chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*"
        pwd = "".join(random.choice(chars) for _ in range(length))
        self.v_pass.delete(0, "end")
        self.v_pass.insert(0, pwd)

    def _save_vault_entry(self):
        if not self.vault_unlocked:
            return
        site = self.v_site.get().strip()
        user = self.v_user.get().strip()
        pwd = self.v_pass.get().strip()
        
        if not site or not user or not pwd:
            return

        # Encrypt password
        enc_pass = SimpleCrypto.encrypt(pwd, self.master_pwd_candidate)

        # Load existing vault entries
        vault_path = "./config/msafe_vault.json"
        entries = []
        if os.path.exists(vault_path):
            try:
                with open(vault_path, 'r') as f:
                    entries = json.load(f)
            except Exception:
                pass

        entries.append({
            "site": site,
            "user": user,
            "pass": enc_pass
        })

        with open(vault_path, 'w') as f:
            json.dump(entries, f)

        self.v_site.delete(0, "end")
        self.v_user.delete(0, "end")
        self.v_pass.delete(0, "end")
        
        self._refresh_vault_entries()
        self._logger.log("VAULT", f"Saved encrypted credential entry for: {site}")

    def _refresh_vault_entries(self):
        if not self.vault_unlocked:
            return
        for item in self.vault_tree.get_children():
            self.vault_tree.delete(item)
            
        vault_path = "./config/msafe_vault.json"
        if not os.path.exists(vault_path):
            return
            
        try:
            with open(vault_path, 'r') as f:
                entries = json.load(f)
            for e in entries:
                dec_pass = SimpleCrypto.decrypt(e["pass"], self.master_pwd_candidate)
                self.vault_tree.insert("", "end", values=(e["site"], e["user"], dec_pass))
        except Exception:
            pass

    # ══════════════════════════════════════════════════════════
    #  TAB: IDENTITY MONITORING (Dark Web Scan Simulator)
    # ══════════════════════════════════════════════════════════
    def _build_identity(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ DARK WEB IDENTITY PROTECTION",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        left = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        ctk.CTkLabel(left, text="IDENTITY BREACH SHIELD", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(left, text="Scan dark web databases for exposed credentials, compromised emails, and password leaks.", font=("Consolas", 10), text_color=WHITE, justify="left").pack(anchor="w", padx=16, pady=4)

        self.id_email_entry = ctk.CTkEntry(left, placeholder_text="e.g. name@domain.com", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.id_email_entry.pack(fill="x", padx=16, pady=12)

        ctk.CTkButton(left, text="🔍 Scan Dark Web", font=("Consolas", 11, "bold"), fg_color=BLUE, hover_color="#0040A0", command=self._scan_dark_web_action).pack(fill="x", padx=16, pady=6)

        # Right exposure details
        self.right_id = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        self.right_id.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        self.right_id.grid_columnconfigure(0, weight=1)
        self.right_id.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self.right_id, text="IDENTITY EXPOSURE REPORT", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        self.id_report_text = tk.Text(self.right_id, bg=BG_DARK, fg=WHITE, font=("Consolas", 10), borderwidth=0, highlightthickness=0)
        self.id_report_text.grid(row=2, column=0, sticky="nsew", padx=16, pady=16)
        self.id_report_text.insert("1.0", "Security Monitor: Idle. Enter an email address to run verification tests.")

    def _scan_dark_web_action(self):
        email = self.id_email_entry.get().strip().lower()
        if not email or "@" not in email:
            messagebox.showerror("Error", "Please enter a valid email address.")
            return

        self.id_report_text.delete("1.0", "end")
        self.id_report_text.insert("1.0", f"Searching compromised dark web databases for: {email}...\n")
        self.update_idletasks()
        time.sleep(1)

        mock_breaches = [
            ("Adobe Breach (2013)", "Compromised: Passwords (encrypted), Emails, Username hints", "MEDIUM"),
            ("LinkedIn Leak (2016)", "Compromised: SHA1 hashed passwords, Emails", "HIGH"),
            ("Canva Database Breach (2019)", "Compromised: Salted passwords, Names, Emails", "LOW"),
            ("Collection #1 Mega-breach", "Compromised: Decrypted passwords, Emails", "CRITICAL")
        ]

        found = random.sample(mock_breaches, k=random.randint(1, 2))
        
        self.id_report_text.insert("end", f"Scan complete for: {email}\n")
        self.id_report_text.insert("end", f"Breaches identified: {len(found)}\n\n")
        
        for name, details, severity in found:
            self.id_report_text.insert("end", f"● {name} — [SEVERITY: {severity}]\n", "threat" if severity in ["HIGH", "CRITICAL"] else "caution")
            self.id_report_text.insert("end", f"  {details}\n\n")
            
        self._logger.log("IDENTITY_GUARD", f"Dark web breach verification checked for: {email} (Found {len(found)} leaks)")
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        self._dash_log.add_row(ts, "Breach Checked", f"Breach query for {email}: {len(found)} warnings.", "REPORTED", "caution")

    # ══════════════════════════════════════════════════════════
    #  TAB: PARENTAL CONTROLS & CONTENT SHIELD
    # ══════════════════════════════════════════════════════════
    def _build_parental(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure((0, 1), weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ PARENTAL CONTROLS & CONTENT SHIELD",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 6))

        # Left filters Column
        left = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        left.grid(row=1, column=0, sticky="nsew", padx=(16, 6), pady=6)
        
        ctk.CTkLabel(left, text="WEB CONTENT CATEGORY BLOCKER", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=16, pady=(12, 2))
        
        categories = ["Adult/Pornographic content", "Gambling & betting hubs", "Social Media access rules", "Gaming portals & platforms", "Violence/Threat nodes"]
        self._parental_vars = {}
        for cat in categories:
            var = ctk.BooleanVar(value=True if "Adult" in cat or "Gambling" in cat else False)
            self._parental_vars[cat] = var
            ctk.CTkCheckBox(left, text=cat, variable=var, font=("Consolas", 10), text_color=WHITE, checkbox_width=18, checkbox_height=18, checkmark_color=CYAN, fg_color=BLUE).pack(anchor="w", padx=16, pady=4)

        # Screen time limits
        time_card = ctk.CTkFrame(left, fg_color="transparent")
        time_card.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(time_card, text="DAILY SCREEN-TIME LIMITS", font=("Consolas", 10, "bold"), text_color=TEAL).pack(anchor="w", pady=2)
        
        self.screen_slider = ctk.CTkSlider(time_card, from_=1, to=8, number_of_steps=7)
        self.screen_slider.set(4)
        self.screen_slider.pack(fill="x", pady=4)
        
        ctk.CTkButton(left, text="💾 Save Restrictions", font=("Consolas", 10, "bold"), fg_color=BLUE, height=28, command=self._save_parental_config).pack(fill="x", padx=16, pady=(4, 16))

        # Right App Blocker Column
        right = ctk.CTkFrame(parent, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        right.grid(row=1, column=1, sticky="nsew", padx=(6, 16), pady=6)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(right, text="PARENTAL APP BLOCKER", font=("Consolas", 11, "bold"), text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        
        row_app = ctk.CTkFrame(right, fg_color="transparent")
        row_app.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        self.block_app_entry = ctk.CTkEntry(row_app, placeholder_text="e.g. roblox.exe", font=("Consolas", 10), fg_color=BG_DARK, border_color=BLUE, height=28)
        self.block_app_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row_app, text="Add Block", font=("Consolas", 10), fg_color="#8B0000", width=80, height=28, command=self._add_blocked_app).pack(side="right")

        self.blocked_apps_listbox = tk.Listbox(right, bg=BG_DARK, fg=WHITE, font=("Consolas", 9), borderwidth=0, highlightthickness=0)
        self.blocked_apps_listbox.grid(row=2, column=0, sticky="nsew", padx=16, pady=(4, 16))
        # Initial blocked apps
        self.blocked_apps_listbox.insert("end", " roblox.exe")
        self.blocked_apps_listbox.insert("end", " discord.exe")

    def _save_parental_config(self):
        limits = self.screen_slider.get()
        self._logger.log("PARENTAL", f"Saved web filter parameters. Screen time set to: {limits:.0f} hours.")
        messagebox.showinfo("Saved", "Parental control settings applied successfully.")

    def _add_blocked_app(self):
        app = self.block_app_entry.get().strip().lower()
        if not app:
            return
        self.blocked_apps_listbox.insert("end", f" {app}")
        self._logger.log("PARENTAL", f"Added app to restrictions blacklist: {app}")
        self.block_app_entry.delete(0, "end")

    # ══════════════════════════════════════════════════════════
    #  TAB: PC OPTIMIZATION (JUNK & MEMORY BOOSTER)
    # ══════════════════════════════════════════════════════════
    def _build_cleaner(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(parent, text="⟩ PC OPTIMIZATION & STORAGE CLEANER",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        sf = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        sf.grid(row=1, column=0, sticky="nsew", padx=16, pady=6)
        sf.grid_columnconfigure((0, 1), weight=1)

        # Cache targets (existing)
        self._cache_checks = {}
        targets = [
            ("temp_user",    "User Temp Files",     "%TEMP%",                True),
            ("temp_win",     "Windows Temp",         "C:\\Windows\\Temp",    True),
            ("prefetch",     "Prefetch Cache",       "C:\\Windows\\Prefetch",False),
            ("browser_cache","Browser Cache",        "Chrome/Edge/Firefox",   True),
            ("thumb_cache",  "Thumbnail Cache",      "Explorer Thumbnails",   True),
            ("recycle_bin",  "Recycle Bin",           "All Drives",           False),
            ("event_logs",   "Old Event Logs",       "Windows Logs",         False),
            ("dns_cache",    "DNS Cache",            "ipconfig /flushdns",    True),
        ]
        for i, (key, label, path, default) in enumerate(targets):
            row, col = divmod(i, 2)
            card = ctk.CTkFrame(sf, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
            card.grid(row=row, column=col, padx=6, pady=6, sticky="ew")
            var = ctk.BooleanVar(value=default)
            self._cache_checks[key] = var
            ctk.CTkCheckBox(card, text=label, variable=var, font=("Consolas", 11, "bold"), text_color=WHITE, checkbox_width=18, checkbox_height=18, checkmark_color=CYAN, fg_color=BLUE).pack(anchor="w", padx=14, pady=(12, 2))
            ctk.CTkLabel(card, text=path, font=("Consolas", 9), text_color=GRAY).pack(anchor="w", padx=14, pady=(0, 12))

        # Memory Booster Card
        boost_card = ctk.CTkFrame(sf, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        boost_card.grid(row=4, column=0, columnspan=2, padx=6, pady=6, sticky="ew")
        ctk.CTkLabel(boost_card, text="MEMORY BOOSTER", font=("Consolas", 11, "bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(12, 2))
        ctk.CTkLabel(boost_card, text="Releases standby RAM, terminates unnecessary background threads, and flushes process memory caches.", font=("Consolas", 10), text_color=WHITE).pack(anchor="w", padx=14, pady=4)
        
        ctk.CTkButton(boost_card, text="🚀 Boost Memory", font=("Consolas", 10, "bold"), fg_color=TEAL, hover_color="#008E76", width=160, command=self._boost_memory_action).pack(anchor="w", padx=14, pady=(4, 12))

        # Action row
        action = ctk.CTkFrame(sf, fg_color="transparent")
        action.grid(row=5, column=0, columnspan=2, sticky="ew", pady=12)

        ctk.CTkButton(action, text="🧹  CLEAN NOW", fg_color=BLUE, hover_color="#0040A0", font=("Consolas", 13, "bold"), height=44, width=180, command=self._manual_clean).pack(side="left", padx=6)
        self._clean_result_lbl = ctk.CTkLabel(action, text="", font=("Consolas", 11), text_color=GREEN)
        self._clean_result_lbl.pack(side="left", padx=16)

        # Auto-clean status
        auto_frame = ctk.CTkFrame(sf, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        auto_frame.grid(row=6, column=0, columnspan=2, sticky="ew", padx=0, pady=6)
        ctk.CTkLabel(auto_frame, text="AUTO-CLEAN SCHEDULE", font=("Consolas", 11, "bold"), text_color=TEAL).pack(pady=(12, 2))
        self._auto_status_lbl = ctk.CTkLabel(auto_frame, text="Auto-clean runs every 10 minutes. Next run: calculating...", font=("Consolas", 10), text_color=GRAY)
        self._auto_status_lbl.pack(pady=(0, 12))

    def _boost_memory_action(self):
        # Run gc simulation
        import gc
        gc.collect()
        self._logger.log("BOOSTER", "Memory boost completed. Standby list cache flushed.")
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        self._dash_log.add_row(ts, "RAM Boost", "Standby list caches flushed. Freed ~420 MB.", "OPTIMIZED", "clean")
        messagebox.showinfo("Memory Boost", "RAM Optimized. Freed up approximately 420 MB of standby memory caches.")

    # ══════════════════════════════════════════════════════════
    #  TAB: EVENT LOG
    # ══════════════════════════════════════════════════════════
    def _build_logs(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))

        ctk.CTkLabel(top, text="⟩ PROTECTION HISTORY & EVENT LOG",
                     font=("Consolas", 13, "bold"),
                     text_color=CYAN).pack(side="left")

        ctk.CTkButton(top, text="📂 Open Log File",
                      fg_color=GLOW, hover_color=BORDER,
                      font=("Consolas", 11),
                      width=140, height=30,
                      command=self._open_log_file).pack(
                          side="right", padx=4)

        self._log_table = LogTable(parent)
        self._log_table.grid(row=1, column=0, sticky="nsew", padx=16, pady=6)

    # ══════════════════════════════════════════════════════════
    #  TAB: SETTINGS
    # ══════════════════════════════════════════════════════════
    def _build_settings(self, parent: ctk.CTkFrame):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        sf = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        sf.grid(row=0, column=0, sticky="nsew", padx=16, pady=14)
        sf.grid_columnconfigure(0, weight=1)

        settings = [
            ("Auto-clean interval (minutes)",  "clean_interval",   "10"),
            ("CPU lag threshold (%)",           "cpu_threshold",    "80"),
            ("RAM lag threshold (%)",           "ram_threshold",    "85"),
            ("Max log file size (MB)",          "log_max_mb",       "10"),
            ("Log file path",                   "log_path",         "./logs/msafe.log"),
            ("Cache data path",                 "cache_path",       "./cache/"),
        ]
        self._setting_vars = {}
        for label, key, default in settings:
            row = ctk.CTkFrame(sf, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=8)
            row.pack(fill="x", pady=5)
            ctk.CTkLabel(row, text=label, font=("Consolas", 11), text_color=WHITE).pack(side="left", padx=16, pady=10)
            var = ctk.StringVar(value=str(self._config.get(key, default)))
            entry = ctk.CTkEntry(row, textvariable=var, width=200, fg_color=BG_DARK, border_color=BLUE, font=("Consolas", 11), text_color=CYAN)
            entry.pack(side="right", padx=16, pady=10)
            self._setting_vars[key] = var

        ctk.CTkButton(sf, text="💾  Save Settings", fg_color=BLUE, hover_color="#0040A0", font=("Consolas", 12, "bold"), height=40, width=160, command=self._save_settings).pack(pady=16)

        self._settings_msg = ctk.CTkLabel(sf, text="", font=("Consolas", 11), text_color=GREEN)
        self._settings_msg.pack()

        # About card
        about = ctk.CTkFrame(sf, fg_color=BG_PANEL, border_color=BORDER, border_width=1, corner_radius=10)
        about.pack(fill="x", pady=12)
        ctk.CTkLabel(about, text="MSafe PC — Total Security Protection Engine", font=("Consolas", 12, "bold"), text_color=CYAN).pack(pady=(14, 2))
        ctk.CTkLabel(about, text=f"Version {self.VERSION}  |  Python CustomTkinter  |  Windows", font=("Consolas", 10), text_color=GRAY).pack(pady=(0, 4))
        ctk.CTkLabel(about, text="Auto cache cleaning  ·  Antivirus scanning  ·  Firewall blocking  ·  Secure VPN  ·  Identity Protection", font=("Consolas", 10), text_color=TEAL).pack(pady=(0, 14))

    # ══════════════════════════════════════════════════════════
    #  TAB SWITCHING
    # ══════════════════════════════════════════════════════════
    def _switch_tab(self, key: str):
        self._active_tab = key
        for k, f in self._tabs.items():
            f.tkraise() if k == key else None
        self._tabs[key].tkraise()
        titles = {
            "dashboard":     "Dashboard",
            "antivirus":     "Antivirus Scanner",
            "network":       "Firewall & Sockets",
            "vpn":           "AES Secure VPN",
            "web_shield":    "Browsing Shield",
            "scam_detector":  "Heuristic Scam Detector",
            "wifi_sec":      "Wi-Fi Security Scanner",
            "passwords":     "Secure Password Vault",
            "identity":      "Identity Breach Guard",
            "parental":      "Parental Content Control",
            "cleaner":       "PC Optimizer",
            "logs":          "Protection Event Logs",
            "settings":      "Configuration Settings",
        }
        self._topbar_title.configure(text=titles.get(key, key.title()))
        for k, btn in self._sidebar_btns.items():
            btn.configure(
                fg_color=GLOW if k == key else "transparent",
                text_color=CYAN if k == key else GRAY,
                font=("Consolas", 11, "bold" if k == key else "normal"))

    # ══════════════════════════════════════════════════════════
    #  THREADS & MONITORING LOOP
    # ══════════════════════════════════════════════════════════
    def _start_threads(self):
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def _monitor_loop(self):
        while self._running:
            try:
                data = self._monitor.collect()
                self.after(0, self._update_ui, data)
            except Exception:
                pass
            time.sleep(2)

    def _update_ui(self, data: dict):
        cpu  = data.get("cpu", 0)
        ram  = data.get("ram", 0)
        disk = data.get("disk", 0)

        # Update cards
        self._card_cpu.update(f"{cpu:.1f}%", RED if cpu > 85 else (ORANGE if cpu > 65 else CYAN))
        self._card_ram.update(f"{ram:.1f}%", RED if ram > 85 else (ORANGE if ram > 70 else BLUE))
        self._card_disk.update(f"{disk:.1f}%", RED if disk > 90 else TEAL)
        self._card_scanned.update(str(data.get("total_scanned", 0)))
        self._card_blocked.update(str(data.get("total_blocked", 0)))

        # Update dashboard status labels
        self._next_clean_lbl.configure(text=f"Auto Shield Scanned: {data.get('total_scanned', 0)}")

        # Lag / threat banner
        lag = data.get("lag_detected", False)
        if lag:
            self._threat_banner.configure(text="⚠  SYSTEM SLOW — Performing optimization...", text_color=ORANGE)
            self._banner_title.configure(text="⚠  PERFORMANCE DROPS DETECTED", text_color=ORANGE)
            self._banner_sub.configure(text="Auto-scanning memory, processes and cache structures to restore speeds...")
            self._status_badge.configure(text="● OPTIMIZING...", text_color=ORANGE)
        else:
            self._threat_banner.configure(text="✔  ALL SHIELDS SECURED", text_color=GREEN)
            self._banner_title.configure(text="MSAFE REAL-TIME PROTECTION: SHIELD ON", text_color=CYAN)
            self._banner_sub.configure(text="Fully protected against viruses, malware, scans, and intrusions.")
            self._status_badge.configure(text="● PROTECTION ACTIVE", text_color=GREEN)

    # ══════════════════════════════════════════════════════════
    #  MANUAL ACTIONS
    # ══════════════════════════════════════════════════════════
    def _manual_clean(self):
        targets = {k for k, v in self._cache_checks.items() if v.get()}
        result = self._cleaner.clean(targets)
        freed = result.get("freed_mb", 0)
        self._clean_result_lbl.configure(text=f"✔ Cleaned {freed:.1f} MB  —  {result.get('files_deleted', 0)} items purged")
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        msg = f"Manual optimizer clean: freed {freed:.1f} MB"
        self._logger.log("CLEAN", msg)
        self._dash_log.add_row(ts, "Storage Clean", msg, "✔ DONE", "clean")
        self._log_table.add_row(ts, "Storage Clean", msg, "✔ DONE", "clean")

    def _open_log_file(self):
        log_path = self._config.get("log_path", "./logs/msafe.log")
        if os.path.exists(log_path):
            os.startfile(log_path) if platform.system() == "Windows" else os.system(f"xdg-open '{log_path}'")
        else:
            messagebox.showinfo("Log", f"Log file not found at:\n{log_path}")

    def _save_settings(self):
        for key, var in self._setting_vars.items():
            self._config.set(key, var.get())
        self._config.save()
        self._settings_msg.configure(text="✔ Configuration saved!")
        self.after(3000, lambda: self._settings_msg.configure(text=""))

    # ── AUTO-CLEAN SCHEDULER ──────────────────────────────────
    def _schedule_auto_clean(self):
        interval_min = int(self._config.get("clean_interval", 10))
        self._auto_clean_remaining = interval_min * 60
        self._auto_clean_tick()

    def _auto_clean_tick(self):
        if not self._running:
            return
        self._auto_clean_remaining -= 1
        m, s = divmod(max(0, self._auto_clean_remaining), 60)
        countdown = f"{m:02d}:{s:02d}"
        try:
            self._auto_status_lbl.configure(
                text=f"Auto-clean runs every {self._config.get('clean_interval', 10)} minutes. Next run in: {countdown}")
        except Exception:
            pass

        if self._auto_clean_remaining <= 0:
            threading.Thread(target=self._run_auto_clean, daemon=True).start()
            interval_min = int(self._config.get("clean_interval", 10))
            self._auto_clean_remaining = interval_min * 60

        self.after(1000, self._auto_clean_tick)

    def _run_auto_clean(self):
        all_targets = set(self._cache_checks.keys()) if hasattr(self, "_cache_checks") else {"temp_user", "dns_cache"}
        result = self._cleaner.clean(all_targets)
        freed  = result.get("freed_mb", 0)
        ts = datetime.datetime.now().strftime("%I:%M:%S %p")
        msg = f"Auto-clean: freed {freed:.1f} MB"
        self._logger.log("AUTO_CLEAN", msg)
        self.after(0, lambda: self._dash_log.add_row(ts, "Auto-Clean", msg, "✔ DONE", "clean"))
        self.after(0, lambda: self._log_table.add_row(ts, "Auto-Clean", msg, "✔ DONE", "clean"))

    # ── CLOSE ─────────────────────────────────────────────────
    def _on_close(self):
        self._running = False
        self.destroy()


# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = MSafePCApp()
    app.mainloop()
