#!/usr/bin/env python3
"""PurOS system tray utility (puros-tray): quick app launcher, low-disk alert, and achievements."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import puros_achievements as ach  # noqa: E402
from puros_common import SHARE, terminal_cmd, ui_lang  # noqa: E402

T = {
    "ru": {"tip": "PurOS · Меню", "about": "О системе", "ach": "Достижения",
           "walls": "Обои PurOS", "pet": "Питомец PurOS", "agy": "Google Antigravity",
           "update": "Обновить систему", "hide": "Скрыть до следующего входа",
           "new": "Новое достижение!", "disk_t": "Гав! Диск почти полный",
           "disk": "Осталось {0} ГБ, хороший мальчик. Почисти кэш пакетов: sudo pacman -Sc"},
    "en": {"tip": "PurOS · Menu", "about": "About PurOS", "ach": "Achievements",
           "walls": "PurOS Wallpapers", "pet": "PurOS Pet", "agy": "Google Antigravity",
           "update": "Update the system", "hide": "Hide until next login",
           "new": "New achievement!", "disk_t": "Woof! Disk almost full",
           "disk": "{0} GB left, good boy. Clean package cache: sudo pacman -Sc"},
    "pl": {"tip": "PurOS · Menu", "about": "O systemie", "ach": "Osiągnięcia",
           "walls": "Tapety PurOS", "pet": "Pupil PurOS", "agy": "Google Antigravity",
           "update": "Zaktualizuj system", "hide": "Ukryj do następnego logowania",
           "new": "Nowe osiągnięcie!", "disk_t": "Hau! Dysk prawie pełny",
           "disk": "Zostało {0} GB. Wyczyść pamięć pakietów: sudo pacman -Sc"},
    "es": {"tip": "PurOS · Menú", "about": "Acerca de PurOS", "ach": "Logros",
           "walls": "Fondos de PurOS", "pet": "Mascota PurOS", "agy": "Google Antigravity",
           "update": "Actualizar el sistema", "hide": "Ocultar hasta el próximo inicio",
           "new": "¡Nuevo logro!", "disk_t": "¡Guau! Disco casi lleno",
           "disk": "Quedan {0} GB, buen chico. Limpia la caché: sudo pacman -Sc"},
}

MENU_CSS = """
QMenu { background: #141414; color: #F5F5F5; border: 3px solid #E0E0E0; border-radius: 12px; padding: 6px;
  font-size: 14px; font-weight: 700; }
QMenu::item { padding: 8px 18px; border-radius: 8px; }
QMenu::item:selected { background: #FFFFFF; color: #000000; }
QMenu::separator { height: 2px; background: #323232; margin: 5px 8px; }
"""
CHECK_MS = 5 * 60 * 1000
DISK_EVERY = 24 * 3600
LOW_FREE, LOW_PART = 5 * 1024 ** 3, 0.05


def launch(*cmd):
    if shutil.which(cmd[0]):
        subprocess.Popen(list(cmd), start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class PurTray:
    def __init__(self, app, lang):
        self.app, self.t, self.lang = app, T.get(lang, T["en"]), lang
        self.last_disk = 0
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(QIcon(str(SHARE / "puros-logo.png")))
            self.tray.setToolTip(self.t["tip"])
            menu = QMenu()
            menu.setStyleSheet(MENU_CSS)
            for key, cmd in [("about", ["puros-about"]), ("ach", ["puros-about", "--tab", "ach"]),
                             ("walls", ["puros-wallpapers-app"]), ("pet", ["puros-pet"]),
                             ("agy", ["agy"])]:
                a = QAction(self.t[key], menu)
                a.triggered.connect(lambda _=False, c=cmd: launch(*c))
                menu.addAction(a)
            up = QAction(self.t["update"], menu)
            up.triggered.connect(lambda: terminal_cmd("puros-update"))
            menu.addAction(up)
            menu.addSeparator()
            hide = QAction(self.t["hide"], menu)
            hide.triggered.connect(app.quit)
            menu.addAction(hide)
            self.menu = menu
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(
                lambda r: launch("puros-about") if r == QSystemTrayIcon.ActivationReason.Trigger else None)
            self.tray.messageClicked.connect(lambda: launch("puros-about", "--tab", "ach"))
            self.tray.show()
        self.timer = QTimer()
        self.timer.timeout.connect(self.check)
        self.timer.start(CHECK_MS)
        QTimer.singleShot(20 * 1000, self.check)

    def say(self, title, text):
        if self.tray and self.tray.supportsMessages():
            self.tray.showMessage(title, text, QIcon(str(SHARE / "puros-logo.png")), 8000)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", "-a", "PurOS", "-i", str(SHARE / "puros-logo.png"),
                            title, text], check=False)

    def check(self):
        try:
            for aid in ach.check():
                emoji, title, how = ach.text(aid, self.lang)
                self.say(self.t["new"], f"{emoji} {title} — {how}")
        except OSError:
            pass
        du = shutil.disk_usage("/")
        if (du.free < LOW_FREE or du.free < du.total * LOW_PART) and time.time() - self.last_disk > DISK_EVERY:
            self.last_disk = time.time()
            self.say(self.t["disk_t"], self.t["disk"].format(f"{du.free / 1024 ** 3:.1f}"))


def main():
    if Path("/run/archiso").exists():
        return 0
    app = QApplication(sys.argv)
    app.setApplicationName("puros-tray")
    app.setDesktopFileName("puros-tray")
    app.setQuitOnLastWindowClosed(False)
    tray = PurTray(app, ui_lang())  # noqa: F841
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
