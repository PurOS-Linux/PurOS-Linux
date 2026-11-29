#!/usr/bin/env python3
"""«About PurOS»: the system, the Pack (Стая — supporters on Boosty) and achievements.
puros-about [--tab system|pack|ach] [--screenshot out.png]

Names of the Pack come from /usr/share/puros-staya/names.txt (its own tiny package, so a new name reaches
everyone with puros-update without rebuilding the branding), one per line (lines starting with # are skipped):
only people who agreed to be listed."""
import os
import platform
import re
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QStackedWidget, QVBoxLayout, QWidget)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import puros_achievements as ach  # noqa: E402
from puros_common import SHARE, detect_desktop, ui_lang  # noqa: E402

LINKS = []

T = {
    "ru": {"title": "О системе", "tabs": ("Система", "Достижения"),
           "rows": ("Версия", "Ядро", "Рабочий стол", "Процессор", "Видеокарта", "Память", "Диск", "Загрузчик"),
           "free": "свободно {0} из {1}", "pack_head": "Стая PurOS",
           "pack_text": "Эти люди поддерживают PurOS на Boosty на уровне «Стая». Спасибо, что вы с нами! 🐺",
           "pack_empty": "Здесь появятся имена тех, кто поддержит PurOS на уровне «Стая».",
           "pack_join": "Стать частью Стаи", "ach_head": "Достижения: {0} из {1}", "locked": "ещё не получено",
           "copy": "Скопировать", "copied": "Скопировано!", "close": "Закрыть"},
    "en": {"title": "About OS", "tabs": ("System", "Achievements"),
           "rows": ("Version", "Kernel", "Desktop", "Processor", "Graphics", "Memory", "Disk", "Boot loader"),
           "free": "{0} free of {1}", "pack_head": "The PurOS Pack",
           "pack_text": "These people support PurOS on Boosty at the «Pack» level. Thank you for being with us! 🐺",
           "pack_empty": "Here will be the names of those who support PurOS at the «Pack» level.",
           "pack_join": "Join the Pack", "ach_head": "Achievements: {0} of {1}", "locked": "not yet earned",
           "copy": "Copy", "copied": "Copied!", "close": "Close"},
    "pl": {"title": "O systemie", "tabs": ("System", "Osiągnięcia"),
           "rows": ("Wersja", "Jądro", "Pulpit", "Procesor", "Grafika", "Pamięć", "Dysk", "Program rozruchowy"),
           "free": "wolne {0} z {1}", "pack_head": "Stado PurOS",
           "pack_text": "Te osoby wspierają PurOS na Boosty na poziomie «Stado». Dziękujemy, że jesteście z nami! 🐺",
           "pack_empty": "Tu pojawią się imiona osób, które wesprą PurOS na poziomie «Stado».",
           "pack_join": "Dołącz do Stada", "ach_head": "Osiągnięcia: {0} z {1}", "locked": "jeszcze nie zdobyte",
           "copy": "Kopiuj", "copied": "Skopiowano!", "close": "Zamknij"},
    "es": {"title": "Acerca del sistema", "tabs": ("Sistema", "Logros"),
           "rows": ("Versión", "Kernel", "Escritorio", "Procesador", "Gráficos", "Memoria", "Disco", "Arranque"),
           "free": "{0} libres de {1}", "pack_head": "La Manada de PurOS",
           "pack_text": "Estas personas apoyan PurOS en Boosty con el nivel «Manada». ¡Gracias por estar con nosotros! 🐺",
           "pack_empty": "Aquí aparecerán los nombres de quienes apoyen PurOS con el nivel «Manada».",
           "pack_join": "Únete a la Manada", "ach_head": "Logros: {0} de {1}", "locked": "aún no conseguido",
           "copy": "Copiar", "copied": "¡Copiado!", "close": "Cerrar"},
}

CSS = """
QWidget#root { background: #0C0C0C; }
QLabel { color: #F5F5F5; font-size: 14px; }
QLabel#head { font-size: 22px; font-weight: 900; color: #FFFFFF; }
QLabel#key { color: #A8A8A8; font-weight: 700; }
QLabel#dim { color: #A8A8A8; }
QLabel#name { font-size: 16px; font-weight: 800; background: #181818; border: 3px solid #E0E0E0;
  border-radius: 12px; padding: 8px 14px; }
QFrame#card { background: transparent; border: 0; }
QPushButton { font-size: 14px; font-weight: 800; border: 3px solid #000000; border-radius: 12px; padding: 7px 16px;
  background: #242424; color: #F5F5F5; }
QPushButton:hover { background: #363636; border-color: #FFFFFF; }
QPushButton#tab[on="true"], QPushButton#primary { background: #FFFFFF; color: #000000; }
QPushButton#link { background: transparent; border: 0; color: #D8D8D8; padding: 2px 6px; text-decoration: underline; }
QScrollArea { border: 0; background: transparent; }
"""


class LatexCard(QFrame):
    """Monochrome card with liquid latex drips along the bottom border."""

    def __init__(self, fill="#181818", border="#E0E0E0", **kw):
        super().__init__(**kw)
        self._fill = fill
        self._border = border

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bot = h - 10
        r = 14
        path = QPainterPath()
        path.moveTo(2 + r, 2)
        path.lineTo(w - 2 - r, 2)
        path.quadTo(w - 2, 2, w - 2, 2 + r)
        path.lineTo(w - 2, bot - r)
        path.quadTo(w - 2, bot, w - 2 - r, bot)
        for pos, rw, dh in [(0.84, 6, 8), (0.60, 7, 9), (0.34, 5, 7), (0.14, 6, 8)]:
            cx = (w - 4) * pos
            if cx + rw * 1.4 < w - 2 - r and cx - rw * 1.4 > 2 + r:
                path.lineTo(cx + rw * 1.35, bot)
                path.cubicTo(cx + rw * 0.7, bot + dh * 0.45, cx + rw, bot + dh - rw * 0.3, cx + rw, bot + dh)
                path.cubicTo(cx + rw, bot + dh + rw * 0.65, cx - rw, bot + dh + rw * 0.65, cx - rw, bot + dh)
                path.cubicTo(cx - rw, bot + dh - rw * 0.3, cx - rw * 0.7, bot + dh * 0.45, cx - rw * 1.35, bot)
        path.lineTo(2 + r, bot)
        path.quadTo(2, bot, 2, bot - r)
        path.lineTo(2, 2 + r)
        path.quadTo(2, 2, 2 + r, 2)
        path.closeSubpath()
        p.fillPath(path, QColor(self._fill))
        p.strokePath(path, QPen(QColor(self._border), 3))
        p.end()


UNITS = ("Б", "КБ", "МБ", "ГБ", "ТБ") if ui_lang() == "ru" else ("B", "KB", "MB", "GB", "TB")


def human(n):
    for i, unit in enumerate(UNITS):
        if n < 1024 or i == len(UNITS) - 1:
            return f"{n:.0f} {unit}" if i < 2 else f"{n:.1f} {unit}"
        n /= 1024


def os_release():
    d = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                d[k] = v.strip().strip('"')
    except OSError:
        pass
    return d


def cpu():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return re.sub(r"\s+", " ", line.split(":", 1)[1]).strip()
    except OSError:
        pass
    return platform.processor() or "—"


def gpu():
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "drivers"))
        from puros_hw import gpus
        names = [g["name"] for g in gpus()]
        return "\n".join(names) if names else "—"
    except Exception:
        return "—"


def memory():
    try:
        kb = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1))
        return human(kb * 1024)
    except (OSError, AttributeError):
        return "—"


def bootloader():
    if Path("/sys/firmware/efi").is_dir() and shutil.which("purboot-theme"):
        return "PurBoot"
    if shutil.which("limine"):   # BIOS PCs (the config sits on the root-only boot partition, so ask the package)
        return "Limine"
    return "GRUB" if Path("/boot/grub/grub.cfg").exists() else "—"


def staya():
    try:
        return [x.strip() for x in STAYA.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    except OSError:
        return []


def system_rows(t):
    r = os_release()
    du = shutil.disk_usage("/")
    de = os.environ.get("XDG_CURRENT_DESKTOP") or detect_desktop()
    session = os.environ.get("XDG_SESSION_TYPE", "")
    return list(zip(t["rows"], [
        r.get("PRETTY_NAME", "PurOS") + (f" ({r['BUILD_ID']})" if r.get("BUILD_ID") else ""),
        platform.release(),
        de + (f" · {session}" if session else ""),
        cpu(), gpu(), memory(), t["free"].format(human(du.free), human(du.total)), bootloader()]))


class About(QWidget):
    def __init__(self, lang, tab="system"):
        super().__init__()
        self.t = t = T.get(lang, T["en"])
        self.lang = lang
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(CSS)
        self.setWindowTitle(t["title"])
        self.setWindowIcon(QIcon.fromTheme("puros-about", QIcon(str(SHARE / "puros-logo.png"))))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 20, 26, 18)
        lay.setSpacing(14)

        top = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QPixmap(str(SHARE / "puros-lockup.png")).scaledToHeight(40, Qt.SmoothTransformation))
        top.addWidget(logo)
        top.addStretch()
        self.tabs = []
        for i, name in enumerate(t["tabs"]):
            b = QPushButton(name, objectName="tab", cursor=Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=i: self.show_tab(i))
            self.tabs.append(b)
            top.addWidget(b)
        lay.addLayout(top)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.system_page())
        self.stack.addWidget(self.ach_page())
        lay.addWidget(self.stack, 1)

        links = QHBoxLayout()
        links.addStretch()
        close = QPushButton(t["close"], cursor=Qt.PointingHandCursor)
        close.clicked.connect(self.close)
        links.addWidget(close)
        lay.addLayout(links)

        self.resize(820, 600)
        self.show_tab({"ach": 1}.get(tab, 0))
        ach.unlock("about")

    def show_tab(self, i):
        self.stack.setCurrentIndex(i)
        for k, b in enumerate(self.tabs):
            b.setProperty("on", "true" if k == i else "false")
            b.style().unpolish(b)
            b.style().polish(b)

    def system_page(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setSpacing(24)
        pic = QLabel(alignment=Qt.AlignBottom | Qt.AlignHCenter)
        pic.setPixmap(QPixmap(str(SHARE / "mascots" / "wave.png")).scaled(230, 320, Qt.KeepAspectRatio,
                                                                           Qt.SmoothTransformation))
        h.addWidget(pic)
        card = LatexCard(objectName="card")
        g = QGridLayout(card)
        g.setContentsMargins(20, 16, 20, 24)
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(10)
        self.rows = system_rows(self.t)
        for i, (k, v) in enumerate(self.rows):
            g.addWidget(QLabel(k, objectName="key"), i, 0, Qt.AlignTop)
            val = QLabel(v)
            val.setWordWrap(True)
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            g.addWidget(val, i, 1)
        copy = QPushButton(self.t["copy"], cursor=Qt.PointingHandCursor)

        def do_copy():
            QApplication.clipboard().setText("\n".join(f"{k}: {v}" for k, v in self.rows))
            copy.setText(self.t["copied"])
            QTimer.singleShot(1500, lambda: copy.setText(self.t["copy"]))
        copy.clicked.connect(do_copy)
        g.addWidget(copy, len(self.rows), 1, Qt.AlignRight)
        h.addWidget(card, 1)
        return w

    def ach_page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        try:
            ach.check()
        except OSError:
            pass
        got = ach.load()
        n = sum(1 for a, _, _ in ach.ACH if a in got)
        v.addWidget(QLabel(self.t["ach_head"].format(n, len(ach.ACH)), objectName="head"))
        box = QWidget()
        box.setStyleSheet("background: transparent;")
        g = QGridLayout(box)
        g.setSpacing(10)
        for i, (aid, _, _) in enumerate(ach.ACH):
            emoji, title, how = ach.text(aid, self.lang)
            on = aid in got
            card = LatexCard(fill="#181818" if on else "#121212", border="#FFFFFF" if on else "#484848", objectName="card")
            card.setProperty("on", "true" if on else "false")
            h = QHBoxLayout(card)
            h.setContentsMargins(12, 8, 12, 16)
            e = QLabel(emoji if on else "🔒")
            e.setStyleSheet("font-size: 26px;")
            h.addWidget(e)
            tx = QLabel(f"<b>{title}</b><br><span style='color:#A8A8A8'>{how if on else how + ' · ' + self.t['locked']}"
                        "</span>")
            tx.setWordWrap(True)
            if not on:
                tx.setStyleSheet("color: #787878;")
            h.addWidget(tx, 1)
            g.addWidget(card, i // 2, i % 2)
        area = QScrollArea(widgetResizable=True)
        area.setWidget(box)
        v.addWidget(area, 1)
        return w


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("puros-about")
    app.setDesktopFileName("puros-about")
    if "Nunito" in QFontDatabase.families():
        app.setFont(QFont("Nunito", 11))
    tab = sys.argv[sys.argv.index("--tab") + 1] if "--tab" in sys.argv[:-1] else "system"
    w = About(ui_lang(), tab)
    w.show()
    if "--screenshot" in sys.argv:
        out = sys.argv[sys.argv.index("--screenshot") + 1]
        QTimer.singleShot(600, lambda: (w.grab().save(out), app.quit()))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
