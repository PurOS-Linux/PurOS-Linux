#!/usr/bin/env python3
"""PurOS achievements: badges stored in ~/.local/share/puros/achievements.json."""
import json
import os
import re
import shutil
import time
from pathlib import Path

DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "puros"
STORE = DATA / "achievements.json"
PACMAN_LOG = Path("/var/log/pacman.log")

ACH = [
    ("hello", "🐾", {"ru": ("Привет, хороший мальчик!", "Первый вход в PurOS"),
                    "en": ("Hello, good boy!", "Log in to PurOS for the first time"),
                    "pl": ("Cześć, PurOS!", "Pierwsze logowanie do PurOS"),
                    "es": ("¡Hola, buen chico!", "Primer inicio en PurOS")}),
    ("update", "⟳", {"ru": ("Свежая система", "Обнови систему: puros-update"),
                    "en": ("Fresh system", "Update the system: puros-update"),
                    "pl": ("Świeży system", "Zaktualizuj system: puros-update"),
                    "es": ("Sistema fresco", "Actualiza el sistema: puros-update")}),
    ("install", "📦", {"ru": ("Свои пакеты", "Поставь программу через pacman или yay"),
                      "en": ("Own packages", "Install software with pacman or yay"),
                      "pl": ("Własne pakiety", "Zainstaluj program przez pacman lub yay"),
                      "es": ("Tus paquetes", "Instala software con pacman o yay")}),
    ("vpn", "🛡", {"ru": ("Под защитой", "Установи или запусти happ-vpn"),
                  "en": ("Protected", "Install or run happ-vpn"),
                  "pl": ("Pod ochroną", "Zainstaluj lub uruchom happ-vpn"),
                  "es": ("Protegido", "Instala o ejecuta happ-vpn")}),
    ("terminal", "⌨", {"ru": ("Мастер терминала", "100 команд в истории терминала"),
                       "en": ("Terminal master", "100 commands in terminal history"),
                       "pl": ("Mistrz terminala", "100 poleceń w historii terminala"),
                       "es": ("Maestro de terminal", "100 comandos en el historial")}),
    ("about", "🔍", {"ru": ("Любопытный нос", "Загляни в «О системе»"),
                    "en": ("Curious nose", "Peek into «About PurOS»"),
                    "pl": ("Ciekawski nos", "Zajrzyj do «O systemie»"),
                    "es": ("Nariz curiosa", "Echa un vistazo a «Acerca de PurOS»")}),
    ("night", "🌙", {"ru": ("Ночной дозор", "Посиди за компьютером после 3 часов ночи"),
                    "en": ("Night watch", "Use the computer after 3 a.m."),
                    "pl": ("Nocna zmiana", "Używaj komputera po 3 w nocy"),
                    "es": ("Guardia nocturna", "Usa el equipo después de las 3 a.m.")}),
    ("week", "📅", {"ru": ("Неделя вместе", "Неделя с PurOS"),
                   "en": ("A week together", "A week with PurOS"),
                   "pl": ("Tydzień razem", "Tydzień z PurOS"),
                   "es": ("Una semana juntos", "Una semana con PurOS")}),
]


def load():
    try:
        d = json.loads(STORE.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STORE.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    tmp.replace(STORE)


def _pacman_counts():
    up = inst = 0
    try:
        with PACMAN_LOG.open(errors="replace") as f:
            for line in f:
                m = re.search(r"\[PACMAN\] Running '(.*)'", line)
                if not m:
                    continue
                words = m.group(1).split()
                op = next((w for w in words[1:] if re.fullmatch(r"-S[a-zA-Z]*", w)), None)
                if not op:
                    continue
                if "u" in op or "y" in op and len(words) == 2:
                    up += 1
                elif any(not w.startswith("-") for w in words[2:]):
                    inst += 1
    except OSError:
        pass
    return up, inst


def _hist_count():
    try:
        return sum(1 for _ in (Path.home() / ".bash_history").open(errors="replace"))
    except OSError:
        return 0


def baseline():
    d = load()
    if "_base" in d:
        return d
    up, inst = _pacman_counts()
    d["_base"] = {"up": up, "inst": inst, "hist": _hist_count(), "since": int(time.time())}
    d.setdefault("hello", int(time.time()))
    save(d)
    return d


def unlock(aid):
    d = load()
    if aid not in d:
        d[aid] = int(time.time())
        save(d)
        return True
    return False


def check():
    d = baseline()
    base = d["_base"]
    now = int(time.time())
    newly = []

    def give(aid, cond):
        if cond and aid not in d:
            d[aid] = now
            newly.append(aid)

    up, inst = _pacman_counts()
    give("update", up > base.get("up", 0))
    give("install", inst > base.get("inst", 0))
    give("vpn", shutil.which("happ") is not None or Path("/opt/Happ/Happ").exists())
    give("terminal", _hist_count() - base.get("hist", 0) >= 100)
    give("night", 3 <= time.localtime().tm_hour < 5)
    give("week", now - base.get("since", now) >= 7 * 86400)
    if newly:
        save(d)
    return newly


def text(aid, lang):
    for i, emoji, names in ACH:
        if i == aid:
            t, h = names.get(lang) or names["en"]
            return emoji, t, h
    return "🐾", aid, ""
