"""Shared helpers for PurOS desktop apps."""
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(os.environ.get("PUROS_ROOT", "/"))
SHARE = ROOT / "usr/share/puros"


def ui_lang():
    conf = ROOT / "etc/puros/settings.conf"
    try:
        for line in conf.read_text(encoding="utf-8").splitlines():
            if line.startswith("UI_LANG="):
                val = line.split("=", 1)[1].strip().strip("\"'")[:2].lower()
                if val in ("ru", "en", "pl", "es"):
                    return val
    except OSError:
        pass
    env = os.environ.get("LANG", "en")[:2].lower()
    return env if env in ("ru", "en", "pl", "es") else "en"


def detect_desktop():
    try:
        r = subprocess.run(["puros-desktop"], capture_output=True, text=True, timeout=3)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return os.environ.get("XDG_CURRENT_DESKTOP", "")


def terminal_cmd(cmd):
    for term, flag in (("konsole", "-e"), ("cosmic-term", "-e"), ("kitty", "-e"),
                       ("alacritty", "-e"), ("xterm", "-e")):
        if shutil.which(term):
            subprocess.Popen([term, flag, "bash", "-c", f"{cmd}; read -p '[Enter] '"],
                             start_new_session=True)
            return
