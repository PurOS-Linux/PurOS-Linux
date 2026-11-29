#!/usr/bin/env python3
"""PurOS welcome tour popup on first login.  puros-welcome [--no-school] [--screenshot out.png [page]]"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from puros_common import SHARE, ui_lang  # noqa: E402

# (image, title, text) per page; clean monochrome PurOS welcome without Puro mascot yet
T = {
    "ru": {"pages": [
        ("mascots/wave.png", "Добро пожаловать в PurOS!",
         "Хороший мальчик! 🐾 Система установлена в чёрно-белом стиле. Давай быстро посмотрим, что уже готово."),
        (None, "Всё уже настроено",
         "⟳ &nbsp;<b>Обновления</b> одной командой <code>puros-update</code>, перед ними делается снимок системы<br>"
         "🛡 &nbsp;<b>Happ VPN</b>: запускай <code>happ-vpn</code> (VLESS / Reality, правило UFW для <code>tun0</code>)<br>"
         "🎮 &nbsp;<b>Драйверы и игры</b>: видеодрайверы подскажет <code>puros-drivers</code><br>"
         "🔒 &nbsp;<b>Приватность</b>: LibreWolf, LibreOffice и фаервол уже включены"),
        ("slides/purboot.png", "Твоё меню загрузки: PurBoot",
         "При включении встречает монохромный PurBoot. Клавиша <b>T</b> меняет тему, а «Снимки системы» и «Другое ядро» выручат, если что-то пошло не так."),
        ("slides/happ_vpn.png", "Приятной работы, хороший мальчик~",
         "Напиши <code>pet</code> или <code>bark</code> в терминале для настроения. Всё готово к работе!"),
    ], "back": "Назад", "next": "Далее", "done": "Погнали! 🐾", "skip": "Пропустить",
        "help": ""},
    "en": {"pages": [
        ("mascots/wave.png", "Welcome to PurOS!",
         "Good boy! 🐾 The system is installed in monochrome style. Let's take a quick look around."),
        (None, "Everything is already set up",
         "⟳ &nbsp;<b>Updates</b> with one command, <code>puros-update</code>, with a system snapshot first<br>"
         "🛡 &nbsp;<b>Happ VPN</b>: run <code>happ-vpn</code> (VLESS / Reality, UFW rule for <code>tun0</code>)<br>"
         "🎮 &nbsp;<b>Graphics drivers</b>: <code>puros-drivers</code> tells you what you need<br>"
         "🔒 &nbsp;<b>Privacy</b>: LibreWolf, LibreOffice and firewall are already on"),
        ("slides/purboot.png", "Your boot menu: PurBoot",
         "Monochrome PurBoot greets you when the PC starts. <b>T</b> changes its theme, and «System snapshots» and «Other kernel» save the day if something goes wrong."),
        ("slides/happ_vpn.png", "Enjoy your system, good boy~",
         "Run <code>pet</code> or <code>bark</code> in a terminal anytime. Everything is ready!"),
    ], "back": "Back", "next": "Next", "done": "Let's go! 🐾", "skip": "Skip",
        "help": ""},
    "pl": {"pages": [
        ("mascots/wave.png", "Witaj w PurOS!",
         "Grzeczny! 🐾 System zainstalowany w stylu czarno-białym. Zobaczmy szybko, co jest gotowe."),
        (None, "Wszystko jest już ustawione",
         "⟳ &nbsp;<b>Aktualizacje</b> jednym poleceniem <code>puros-update</code>, najpierw migawka systemu<br>"
         "🛡 &nbsp;<b>Happ VPN</b>: wpisz <code>happ-vpn</code> (VLESS / Reality, reguła UFW dla <code>tun0</code>)<br>"
         "🎮 &nbsp;<b>Sterowniki grafiki</b> podpowie <code>puros-drivers</code><br>"
         "🔒 &nbsp;<b>Prywatność</b>: LibreWolf, LibreOffice i zapora są już włączone"),
        ("slides/purboot.png", "Twoje menu startowe: PurBoot",
         "Monochromatyczny PurBoot wita cię po włączeniu. Klawisz <b>T</b> zmienia motyw, a «Migawki systemu» i «Inne jądro» pomogą, gdy coś pójdzie nie tak."),
        ("slides/happ_vpn.png", "Miłej pracy! 🐾",
         "Wpisz <code>pet</code> lub <code>bark</code> w terminalu. Wszystko gotowe!"),
    ], "back": "Wstecz", "next": "Dalej", "done": "Lecimy! 🐾", "skip": "Pomiń",
        "help": ""},
    "es": {"pages": [
        ("mascots/wave.png", "¡Bienvenido a PurOS!",
         "¡Buen chico! 🐾 El sistema está instalado en estilo monocromo. Veamos rápido qué hay."),
        (None, "Todo está ya configurado",
         "⟳ &nbsp;<b>Actualizaciones</b> con un solo comando, <code>puros-update</code>, con una instantánea antes<br>"
         "🛡 &nbsp;<b>Happ VPN</b>: ejecuta <code>happ-vpn</code> (VLESS / Reality, regla UFW para <code>tun0</code>)<br>"
         "🎮 &nbsp;<b>Drivers gráficos</b>: <code>puros-drivers</code> te dice cuál necesitas<br>"
         "🔒 &nbsp;<b>Privacidad</b>: LibreWolf, LibreOffice y el cortafuegos ya están activados"),
        ("slides/purboot.png", "Tu menú de arranque: PurBoot",
         "PurBoot monocromo te recibe al encender. La tecla <b>T</b> cambia el tema, e «Instantáneas» y «Otro kernel» te salvan si algo sale mal."),
        ("slides/happ_vpn.png", "¡Disfruta tu sistema, buen chico~",
         "Ejecuta <code>pet</code> o <code>bark</code> en la terminal cuando quieras. ¡Todo listo!"),
    ], "back": "Atrás", "next": "Siguiente", "done": "¡Vamos! 🐾", "skip": "Saltar",
        "help": ""},
}

CSS = """
#card { background: transparent; border: 0; }
QLabel { color: #F5F5F5; }
#title { font-size: 26px; font-weight: 900; color: #FFFFFF; }
#text { font-size: 16px; color: #DCDCDC; }
#help { font-size: 14px; color: #A8A8A8; }
#dot { background: #363636; border-radius: 5px; }
#dot[on="true"] { background: #FFFFFF; }
QPushButton { font-size: 15px; font-weight: 800; border: 3px solid #000000; border-radius: 14px; padding: 8px 20px;
  background: #242424; color: #F5F5F5; }
QPushButton:hover { background: #363636; border-color: #FFFFFF; }
QPushButton#primary { background: #FFFFFF; color: #000000; }
QPushButton#primary:hover { background: #DCDCDC; }
QPushButton#skip { background: transparent; border: 0; color: #A8A8A8; padding: 4px 8px; }
QPushButton#skip:hover { color: #FFFFFF; }
"""


class LatexFrame(QFrame):
    """Rounded card with liquid latex drips hanging along the bottom edge."""

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bot = h - 14
        r = 22
        path = QPainterPath()
        path.moveTo(2 + r, 2)
        path.lineTo(w - 2 - r, 2)
        path.quadTo(w - 2, 2, w - 2, 2 + r)
        path.lineTo(w - 2, bot - r)
        path.quadTo(w - 2, bot, w - 2 - r, bot)
        # Organic liquid latex drips along bottom edge (right to left)
        drips = [(0.86, 7, 12), (0.72, 5, 9), (0.55, 8, 13), (0.36, 6, 10), (0.18, 7, 12)]
        for pos, rw, dh in drips:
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
        p.fillPath(path, QColor("#141414"))
        p.strokePath(path, QPen(QColor("#E0E0E0"), 3))
        p.end()


def compositing():
    """Is a compositor running? Without one (LXQt/Openbox, plain X11 WMs) a translucent window paints its
    see-through corners black, so the popup then drops the rounded-corner trick. Wayland always composites;
    on X11 the compositor owns the _NET_WM_CM_S<screen> selection (EWMH)."""
    if os.environ.get("WAYLAND_DISPLAY"):
        return True
    try:
        import ctypes
        import ctypes.util
        x = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
        x.XOpenDisplay.argtypes, x.XOpenDisplay.restype = [ctypes.c_char_p], ctypes.c_void_p
        x.XDefaultScreen.argtypes = [ctypes.c_void_p]
        x.XInternAtom.argtypes, x.XInternAtom.restype = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int], ctypes.c_ulong
        x.XGetSelectionOwner.argtypes, x.XGetSelectionOwner.restype = [ctypes.c_void_p, ctypes.c_ulong], ctypes.c_ulong
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
        d = x.XOpenDisplay(None)
        if not d:
            return True
        owner = x.XGetSelectionOwner(d, x.XInternAtom(d, f"_NET_WM_CM_S{x.XDefaultScreen(d)}".encode(), 0))
        x.XCloseDisplay(d)
        return owner != 0
    except Exception:
        return True


class Welcome(QDialog):
    def __init__(self, lang):
        super().__init__()
        self.t = T.get(lang, T["en"])
        self.setWindowTitle(self.t["pages"][0][1])
        self.setWindowIcon(QIcon.fromTheme("puros-welcome", QIcon(str(SHARE / "puros-logo.png"))))
        # a borderless popup with rounded corners, not an app window
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        comp = compositing()
        if comp:
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setStyleSheet(CSS)
        else:  # no compositor: a plain square card, no see-through corners or shadow margin
            self.setStyleSheet(CSS + "QDialog { background: #0C0C0C; }")
        self.drag = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(*(4 * [24 if comp else 0]))
        card = LatexFrame(objectName="card")
        if comp:
            shadow = QGraphicsDropShadowEffect(blurRadius=40, offset=QPoint(0, 10), color=QColor(0, 0, 0, 190))
            card.setGraphicsEffect(shadow)
        outer.addWidget(card)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(34, 18, 34, 34)

        top = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QPixmap(str(SHARE / "puros-lockup.png")).scaledToHeight(30, Qt.SmoothTransformation))
        top.addWidget(logo)
        top.addStretch()
        skip = QPushButton(self.t["skip"], objectName="skip", cursor=Qt.PointingHandCursor)
        skip.clicked.connect(self.accept)
        top.addWidget(skip)
        lay.addLayout(top)

        self.stack = QStackedWidget()
        # the PurBoot page only where PurBoot boots this PC (UEFI); old PCs get Limine (BIOS)
        purboot = Path("/sys/firmware/efi").is_dir() and Path("/usr/bin/purboot-theme").exists()
        self.t = dict(self.t, pages=[pg for pg in self.t["pages"] if pg[0] != "slides/purboot.png" or purboot
                                     or "--all" in sys.argv])
        for img, title, text in self.t["pages"]:
            self.stack.addWidget(self.page(img, title, text))
        lay.addWidget(self.stack, 1)

        self.help = QLabel("", objectName="help", alignment=Qt.AlignCenter)
        self.help.setVisible(False)

        bottom = QHBoxLayout()
        self.back = QPushButton(self.t["back"], cursor=Qt.PointingHandCursor)
        self.back.clicked.connect(lambda: self.go(self.stack.currentIndex() - 1))
        bottom.addWidget(self.back)
        bottom.addStretch()
        self.dots = []
        for _ in self.t["pages"]:
            d = QFrame(objectName="dot")
            d.setFixedSize(10, 10)
            self.dots.append(d)
            bottom.addWidget(d)
        bottom.addStretch()
        self.next = QPushButton(objectName="primary", cursor=Qt.PointingHandCursor)
        self.next.clicked.connect(self.forward)
        bottom.addWidget(self.next)
        lay.addLayout(bottom)

        self.resize(780, 560)
        self.go(0)

    def page(self, img, title, text):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 6, 0, 6)
        v.addStretch()
        if img:
            pic = QLabel(alignment=Qt.AlignCenter)
            pm = QPixmap(str(SHARE / img))
            pic.setPixmap(pm.scaled(520, 230, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            v.addWidget(pic)
        t = QLabel(title, objectName="title", alignment=Qt.AlignCenter)
        v.addWidget(t)
        x = QLabel(text, objectName="text", alignment=Qt.AlignLeft if not img else Qt.AlignCenter)
        x.setWordWrap(True)
        x.setTextFormat(Qt.RichText)
        if not img:
            x.setStyleSheet("font-size: 17px; line-height: 160%;")
        v.addWidget(x)
        v.addStretch()
        return w

    def go(self, i):
        n = self.stack.count()
        i = max(0, min(i, n - 1))
        self.stack.setCurrentIndex(i)
        self.back.setVisible(i > 0)
        self.help.setVisible(i == n - 1)
        self.next.setText(self.t["done"] if i == n - 1 else self.t["next"])
        for k, d in enumerate(self.dots):
            d.setProperty("on", "true" if k == i else "false")
            d.style().unpolish(d)
            d.style().polish(d)

    def forward(self):
        if self.stack.currentIndex() == self.stack.count() - 1:
            self.accept()
        else:
            self.go(self.stack.currentIndex() + 1)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter):
            self.forward()
        elif e.key() == Qt.Key_Left:
            self.go(self.stack.currentIndex() - 1)
        else:
            super().keyPressEvent(e)  # Esc closes, like skip

    # borderless: drag the popup by any empty spot
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, _e):
        self.drag = None


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("puros-welcome")
    app.setDesktopFileName("puros-welcome")
    if "Nunito" in QFontDatabase.families():
        app.setFont(QFont("Nunito", 11))
    w = Welcome(ui_lang())
    if "--screenshot" in sys.argv:
        i = sys.argv.index("--screenshot")
        page = int(sys.argv[i + 2]) if len(sys.argv) > i + 2 else 0
        w.go(page)
        w.show()
        QTimer.singleShot(500, lambda: (w.grab().save(sys.argv[i + 1]), app.quit()))
        return app.exec()
    w.show()
    app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
