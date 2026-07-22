# MSafe PC — Complete Guide

## 📁 Project Files
```
msafe_pc/
├── main.py          ← Main app (UI + all tabs)
├── monitor.py       ← CPU/RAM/Disk real-time monitor
├── cleaner.py       ← Cache engine (Temp/Browser/DNS...)
├── logger.py        ← Event logging to file
├── config.py        ← JSON config loader/saver
├── requirements.txt ← Python dependencies
├── build.bat        ← One-click Windows .EXE builder
├── assets/
│   └── msafe_icon.ico
├── logs/            ← Created on first run
├── cache/           ← Created on first run
└── config/          ← Created on first run
    └── msafe_config.json
```

## 🚀 Run on Windows (Development)

```bash
# 1. Install Python 3.11+ from https://python.org
# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python main.py
```

## 📦 Build .EXE (Production)

Double-click `build.bat` — output is `dist\MSafe_PC.exe`

## ⚙️ Features
- Auto cache-clean every 10 minutes (configurable)
- Real-time CPU / RAM / Disk arc meters
- Lag detection → auto kill high-CPU processes
- 8 cache targets (Temp, Browser, DNS, Prefetch...)
- Event log with rotation
- Dark blue/cyan MSafe theme
