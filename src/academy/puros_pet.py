#!/usr/bin/env python3
"""PurOS Desktop Pet (puros-pet): interactive monochrome companion inspired by desktop-pet sandboxes."""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QTransform,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from puros_common import SHARE, ui_lang  # noqa: E402

STATE_DIR = Path.home() / ".local/share/puros"
STATE_FILE = STATE_DIR / "pet.json"
PACKS_DIR = STATE_DIR / "pet-packs"
AUTOSTART_USER = Path.home() / ".config/autostart/puros-pet.desktop"
SERVER_NAME = f"puros-pet-{os.environ.get('USER', 'user')}"

DEFAULT_CFG = {
    "pack": "dog",
    "scale": 1.0,
    "speed": 1.0,
    "bubble_freq": "normal",
    "gravity": True,
    "follow_cursor": False,
    "high_score": 0,
    "pets": 0,
    "treats": 0,
    "naps": 0,
}

T = {
    "ru": {
        "title": "Питомец PurOS",
        "pet_name": "Пёс PurOS",
        "pat": "Погладить 🐾",
        "spawn": "Положить предмет",
        "treat": "Вкусняшка (Косточка)",
        "bed": "Тёплая лежанка",
        "coffee": "Кружка кофе",
        "ball": "Прыгучий мячик",
        "shield": "Щит Happ VPN",
        "game": "Мини-игра: Прыжки по латексу",
        "speak": "Поговорить",
        "sleep": "Уложить спать",
        "wake": "Разбудить",
        "zoomies": "Побегать!",
        "settings": "Настройки питомца",
        "clear_items": "Убрать предметы",
        "quit": "Отправить спать (выход)",
        "set_title": "Настройки питомца PurOS",
        "pack": "Набор спрайтов",
        "open_packs": "Папка модов (pet-packs)",
        "scale": "Размер",
        "speed": "Скорость",
        "bubbles": "Реплики",
        "freq_often": "Часто",
        "freq_normal": "Обычно",
        "freq_rare": "Редко",
        "freq_off": "Выключены",
        "gravity": "Гравитация (садится на край экрана)",
        "cursor": "Иногда бегать за курсором",
        "autostart": "Запускать при входе в систему",
        "stats": "Статистика: поглажен {pets} раз · вкусняшек {treats} · снов {naps} · рекорд {hi}",
        "save": "Сохранить",
        "game_title": "Прыжки по латексу — PurOS",
        "game_hint": "Пробел / ↑ / Клик — прыжок (дважды для двойного прыжка)",
        "game_over": "Ой, латекс! Нажми Пробел или кликни, чтобы начать заново",
        "score": "Счёт: {0}   Рекорд: {1}",
        "phrases_idle": [
            "Хороший мальчик на страже системы~ 🐾",
            "Гав! Проверь обновления через puros-update",
            "Если нужен VPN — в терминале есть happ-vpn",
            "Попробуй agy для запуска Google Antigravity!",
            "Погладь меня двойным кликом, я не кусаюсь!",
            "Монохром — это стиль. Латекс — это характер.",
        ],
        "phrases_pat": [
            "Мурр-гав! Ещё погладь~ ♥",
            "Хороший мальчик! Спасибо 🐾",
            "Ушки довольно шевелятся~",
            "Лучший день в PurOS!",
        ],
        "phrases_drag": [
            "Эй! Осторожно, я не чемодан! >:3",
            "Грр! Поставь меня на место!",
            "Лечу-лечу над рабочим столом!",
        ],
        "phrases_treat": [
            "Хрум-хрум~ Какая вкусная косточка!",
            "Спасибо за перекус! +10 к настроению",
        ],
        "phrases_coffee": [
            "Кофеин! Готов кодить в agy на полной скорости! ⚡",
            "Ух! Зумис активирован!",
        ],
        "phrases_bed": [
            "Мягкая лежанка... укладываюсь спать 💤",
            "Тёплое место найдено, zzz...",
        ],
        "phrases_ball": [
            "Боинг! Лови мячик!",
            "Весёлая штука! 🐾",
        ],
        "vpn_on": "Щит активен: туннель tun0 поднят! 🛡",
        "vpn_off": "Щит пуст: tun0 не найден. Запусти happ-vpn!",
        "bat_low": "Батарея {0}%! Подключи зарядку, гав!",
        "pack_readme": (
            "# Пользовательские наборы спрайтов для PurOS Pet\n"
            "Создайте здесь подпапку (например, my-pet/) и положите в неё PNG с прозрачным фоном:\n"
            "- wave.png (или idle.png) — основной спрайт\n"
            "- grr.png (или drag.png) — при перетаскивании\n"
            "- timer.png (или sleep.png) — когда спит\n"
            "- pack.json (необязательно): {\"name\": \"Моё имя\"}\n"
        ),
    },
    "en": {
        "title": "PurOS Pet",
        "pet_name": "PurOS Dog",
        "pat": "Pet 🐾",
        "spawn": "Spawn Item",
        "treat": "Treat Bone",
        "bed": "Cozy Bed",
        "coffee": "Coffee Mug",
        "ball": "Bouncy Ball",
        "shield": "Happ VPN Shield",
        "game": "Mini-Game: Latex Runner",
        "speak": "Speak",
        "sleep": "Take a Nap",
        "wake": "Wake Up",
        "zoomies": "Zoomies!",
        "settings": "Pet Settings",
        "clear_items": "Clear Items",
        "quit": "Go to Sleep (Quit)",
        "set_title": "PurOS Pet Settings",
        "pack": "Sprite Pack",
        "open_packs": "Open Mods Folder (pet-packs)",
        "scale": "Scale",
        "speed": "Walk Speed",
        "bubbles": "Speech Bubbles",
        "freq_often": "Often",
        "freq_normal": "Normal",
        "freq_rare": "Rare",
        "freq_off": "Off",
        "gravity": "Gravity (land at screen bottom)",
        "cursor": "Sometimes follow cursor",
        "autostart": "Start automatically on login",
        "stats": "Stats: petted {pets}× · treats {treats} · naps {naps} · best {hi}",
        "save": "Save",
        "game_title": "Latex Runner — PurOS",
        "game_hint": "Space / Up / Click to jump (press twice for double jump)",
        "game_over": "Splashed! Press Space or click to retry",
        "score": "Score: {0}   Best: {1}",
        "phrases_idle": [
            "Good boy guarding your PurOS desktop~ 🐾",
            "Woof! Try agy for Google Antigravity",
            "Need VPN? happ-vpn is ready in your terminal!",
            "Double-click me for pets~",
            "Pure monochrome style, zero bloat.",
        ],
        "phrases_pat": [
            "Happy tail wags~ ♥",
            "Good boy mode: activated! 🐾",
            "More headpats please!",
        ],
        "phrases_drag": [
            "Hey! Careful with the paws! >:3",
            "Grr! Put me down!",
            "Flying across the workspace!",
        ],
        "phrases_treat": ["Crunch crunch~ Delicious treat!"],
        "phrases_coffee": ["Caffeine boost! Time to code in agy! ⚡"],
        "phrases_bed": ["Cozy cushion... curling up 💤"],
        "phrases_ball": ["Boing! Catch that ball!"],
        "vpn_on": "Shield active: tun0 tunnel is up! 🛡",
        "vpn_off": "No tun0 interface yet — run happ-vpn!",
        "bat_low": "Battery at {0}%! Plug in the charger!",
        "pack_readme": (
            "# Custom Sprite Packs for PurOS Pet\n"
            "Create a subfolder here (e.g. my-pet/) with transparent PNGs:\n"
            "- wave.png (or idle.png)\n- grr.png (or drag.png)\n- timer.png (or sleep.png)\n"
            "- optional pack.json: {\"name\": \"Display Name\"}\n"
        ),
    },
    "pl": {
        "title": "Pupil PurOS",
        "pet_name": "Pies PurOS",
        "pat": "Pogłaszcz 🐾",
        "spawn": "Połóż przedmiot",
        "treat": "Przysmak (Kostka)",
        "bed": "Legowisko",
        "coffee": "Kubek kawy",
        "ball": "Piłeczka",
        "shield": "Tarcza Happ VPN",
        "game": "Mini-gra: Skoki po lateksie",
        "speak": "Powiedz coś",
        "sleep": "Uśpij",
        "wake": "Obudź",
        "zoomies": "Biegaj!",
        "settings": "Ustawienia pupila",
        "clear_items": "Usuń przedmioty",
        "quit": "Idź spać (Wyjdź)",
        "set_title": "Ustawienia pupila PurOS",
        "pack": "Zestaw sprite'ów",
        "open_packs": "Folder modów (pet-packs)",
        "scale": "Rozmiar",
        "speed": "Prędkość",
        "bubbles": "Dymki mowy",
        "freq_often": "Często",
        "freq_normal": "Normalnie",
        "freq_rare": "Rzadko",
        "freq_off": "Wyłączone",
        "gravity": "Grawitacja (opadanie na dół ekranu)",
        "cursor": "Czasem podążaj za kursorem",
        "autostart": "Uruchamiaj przy logowaniu",
        "stats": "Statystyki: głaskanie {pets} · przysmaki {treats} · drzemki {naps} · rekord {hi}",
        "save": "Zapisz",
        "game_title": "Skoki po lateksie — PurOS",
        "game_hint": "Spacja / ↑ / Klik — skok (podwójny skok w powietrzu)",
        "game_over": "Ups! Naciśnij Spację lub kliknij, aby zagrać ponownie",
        "score": "Wynik: {0}   Rekord: {1}",
        "phrases_idle": [
            "Dobry piesek pilnuje systemu~ 🐾",
            "Hau! Wypróbuj agy dla Google Antigravity",
            "Potrzebujesz VPN? Użyj happ-vpn w terminalu",
        ],
        "phrases_pat": ["Szczęśliwe machanie ogonem~ ♥", "Dobry piesek! 🐾"],
        "phrases_drag": ["Hej! Ostrożnie! >:3", "Grr! Postaw mnie na ziemi!"],
        "phrases_treat": ["Chrup-chrup~ Pyszna kostka!"],
        "phrases_coffee": ["Kofeina! Czas na kod w agy! ⚡"],
        "phrases_bed": ["Miękkie legowisko... idę spać 💤"],
        "phrases_ball": ["Hop! Piłeczka!"],
        "vpn_on": "Tarcza aktywna: tunel tun0 działa! 🛡",
        "vpn_off": "Brak tun0 — uruchom happ-vpn!",
        "bat_low": "Bateria {0}%! Podłącz ładowarkę!",
        "pack_readme": "# Własne zestawy sprite'ów: utwórz podfolder z wave.png, grr.png, timer.png\n",
    },
    "es": {
        "title": "Mascota PurOS",
        "pet_name": "Perro PurOS",
        "pat": "Acariciar 🐾",
        "spawn": "Soltar objeto",
        "treat": "Premio (Hueso)",
        "bed": "Cama cómoda",
        "coffee": "Taza de café",
        "ball": "Pelota saltarina",
        "shield": "Escudo Happ VPN",
        "game": "Minijuego: Salto de látex",
        "speak": "Hablar",
        "sleep": "Dormir",
        "wake": "Despertar",
        "zoomies": "¡Correr!",
        "settings": "Ajustes de la mascota",
        "clear_items": "Limpiar objetos",
        "quit": "Ir a dormir (Salir)",
        "set_title": "Ajustes de Mascota PurOS",
        "pack": "Paquete de sprites",
        "open_packs": "Abrir carpeta de mods (pet-packs)",
        "scale": "Tamaño",
        "speed": "Velocidad",
        "bubbles": "Globos de texto",
        "freq_often": "A menudo",
        "freq_normal": "Normal",
        "freq_rare": "Raro",
        "freq_off": "Apagado",
        "gravity": "Gravedad (bajar al borde inferior)",
        "cursor": "Seguir al cursor a veces",
        "autostart": "Iniciar al abrir sesión",
        "stats": "Estadísticas: caricias {pets} · premios {treats} · siestas {naps} · récord {hi}",
        "save": "Guardar",
        "game_title": "Salto de látex — PurOS",
        "game_hint": "Espacio / ↑ / Clic para saltar (doble salto disponible)",
        "game_over": "¡Oh! Pulsa Espacio o haz clic para reiniciar",
        "score": "Puntos: {0}   Récord: {1}",
        "phrases_idle": [
            "Buen chico cuidando tu PurOS~ 🐾",
            "¡Guau! Prueba agy para Google Antigravity",
            "¿Necesitas VPN? happ-vpn está listo en la terminal",
        ],
        "phrases_pat": ["¡Colita feliz~ ♥", "¡Buen chico! 🐾"],
        "phrases_drag": ["¡Oye! ¡Con cuidado! >:3", "¡Grr! ¡Bájame!"],
        "phrases_treat": ["¡Ñam ñam~ Qué rico hueso!"],
        "phrases_coffee": ["¡Cafeína! ¡A programar en agy! ⚡"],
        "phrases_bed": ["Camita suave... a dormir 💤"],
        "phrases_ball": ["¡Boing! ¡Atrapa la pelota!"],
        "vpn_on": "Escudo activo: ¡túnel tun0 arriba! 🛡",
        "vpn_off": "Sin tun0 todavía — ¡ejecuta happ-vpn!",
        "bat_low": "¡Batería al {0}%! ¡Conecta el cargador!",
        "pack_readme": "# Paquetes personalizados: crea una subcarpeta con wave.png, grr.png, timer.png\n",
    },
}

MENU_CSS = """
QMenu { background: #101010; color: #F5F5F5; border: 2px solid #E8E8E8; border-radius: 12px;
  padding: 6px; font-size: 13px; font-weight: 700; }
QMenu::item { padding: 7px 16px; border-radius: 7px; }
QMenu::item:selected { background: #FFFFFF; color: #000000; }
QMenu::separator { height: 1px; background: #2E2E2E; margin: 4px 8px; }
"""

DIALOG_CSS = """
QDialog { background: #0C0C0C; color: #F5F5F5; border: 2px solid #3A3A3A; border-radius: 14px; }
QLabel { color: #F0F0F0; font-size: 13px; }
QComboBox, QPushButton { background: #1A1A1A; color: #FFFFFF; border: 1.5px solid #444444;
  border-radius: 8px; padding: 6px 12px; font-weight: 700; }
QPushButton:hover, QComboBox:hover { border-color: #FFFFFF; background: #242424; }
QPushButton#primary { background: #FFFFFF; color: #000000; border: 2px solid #FFFFFF; }
QPushButton#primary:hover { background: #DCDCDC; }
QCheckBox { color: #EDEDED; spacing: 8px; font-size: 13px; }
"""


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    try:
        if STATE_FILE.exists():
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
    except (OSError, ValueError):
        pass
    return cfg


def save_cfg(cfg):
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def ensure_packs_dir(t):
    try:
        PACKS_DIR.mkdir(parents=True, exist_ok=True)
        readme = PACKS_DIR / "README.txt"
        if not readme.exists():
            readme.write_text(t["pack_readme"], encoding="utf-8")
    except OSError:
        pass


def list_packs(t):
    packs = [("dog", t["pet_name"], SHARE / "mascots")]
    for root in (SHARE / "pet-packs", PACKS_DIR):
        if not root.is_dir():
            continue
        for sub in sorted(root.iterdir()):
            if not sub.is_dir():
                continue
            if any((sub / name).is_file() for name in ("wave.png", "idle.png")):
                title = sub.name
                meta = sub / "pack.json"
                if meta.is_file():
                    try:
                        title = json.loads(meta.read_text(encoding="utf-8")).get("name", title)
                    except (OSError, ValueError):
                        pass
                packs.append((f"custom:{sub}", title, sub))
    return packs


def trim_and_scale(path: Path, target_h: int) -> QPixmap:
    img = QImage(str(path))
    if img.isNull():
        return QPixmap()
    img = img.convertToFormat(QImage.Format_RGBA8888)
    w, h = img.width(), img.height()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if img.pixelColor(x, y).alpha() > 16:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
    if max_x >= min_x and max_y >= min_y:
        pad = 2
        min_x = max(0, min_x - pad)
        min_y = max(0, min_y - pad)
        max_x = min(w - 1, max_x + pad)
        max_y = min(h - 1, max_y + pad)
        img = img.copy(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
    pm = QPixmap.fromImage(img)
    return pm.scaledToHeight(max(40, target_h), Qt.SmoothTransformation)


def draw_latex_drips(p: QPainter, x: float, y: float, w: float, fill: QColor):
    """Draw PurOS signature liquid-latex bottom drips along a horizontal edge."""
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(fill)
    path = QPainterPath()
    blobs = [(0.14, 7), (0.30, 12), (0.52, 6), (0.72, 10), (0.86, 7)]
    for frac, drop in blobs:
        cx = x + w * frac
        path.moveTo(cx - 5, y)
        path.cubicTo(cx - 4, y + drop * 0.9, cx - 2, y + drop, cx, y + drop)
        path.cubicTo(cx + 2, y + drop, cx + 4, y + drop * 0.9, cx + 5, y)
        path.closeSubpath()
    p.drawPath(path)
    p.restore()


class LatexBubble(QWidget):
    """Floating monochrome speech bubble anchored above the pet."""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._text = ""
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def speak(self, text: str, ms: int = 4800):
        self._text = text
        font = QFont("Sans Serif", 10, QFont.Bold)
        self.setFont(font)
        fm = self.fontMetrics()
        rect = fm.boundingRect(QRect(0, 0, 230, 120), Qt.TextWordWrap, text)
        self.resize(max(110, rect.width() + 28), max(46, rect.height() + 34))
        self.update()
        self.show()
        self.raise_()
        self._hide_timer.start(ms)

    def paintEvent(self, _e):
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(4, 4, self.width() - 8, self.height() - 20)
        p.setPen(QPen(QColor("#F5F5F5"), 2))
        p.setBrush(QColor(14, 14, 14, 240))
        p.drawRoundedRect(box, 11, 11)
        draw_latex_drips(p, box.left() + 8, box.bottom() - 1, box.width() - 16, QColor(245, 245, 245))
        # Pointer tail centered
        cx = self.width() / 2
        tail = QPainterPath()
        tail.moveTo(cx - 7, box.bottom() - 1)
        tail.lineTo(cx, self.height() - 4)
        tail.lineTo(cx + 7, box.bottom() - 1)
        p.setPen(QPen(QColor("#F5F5F5"), 2))
        p.setBrush(QColor(14, 14, 14, 240))
        p.drawPath(tail)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(box.adjusted(10, 6, -10, -6), Qt.AlignCenter | Qt.TextWordWrap, self._text)


class ItemWindow(QWidget):
    """Spawnable draggable desktop prop that the pet spots and interacts with."""

    clicked = Signal(object)

    def __init__(self, kind: str, pos: QPoint):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.kind = kind
        self.dragging = False
        self.drag_off = QPoint()
        self.vx = 0.0
        self.vy = 0.0
        self.age = 0.0
        self.size_px = 58 if kind == "bed" else 48
        self.resize(self.size_px, self.size_px)
        self.move(pos)
        self.show()

    def center_pos(self) -> QPointF:
        return QPointF(self.x() + self.width() / 2, self.y() + self.height() / 2)

    def step_physics(self, work: QRect):
        self.age += 0.025
        if self.dragging:
            return
        if self.kind == "ball":
            self.vy += 0.48
            nx = self.x() + self.vx
            ny = self.y() + self.vy
            floor_y = work.bottom() - self.height()
            if ny >= floor_y:
                ny = floor_y
                self.vy = -abs(self.vy) * 0.72 if abs(self.vy) > 1.8 else 0.0
                self.vx *= 0.94
            if nx <= work.left():
                nx = work.left()
                self.vx = abs(self.vx) * 0.8
            elif nx >= work.right() - self.width():
                nx = work.right() - self.width()
                self.vx = -abs(self.vx) * 0.8
            self.move(int(nx), int(ny))
        else:
            floor_y = work.bottom() - self.height()
            if self.y() < floor_y:
                self.vy += 0.55
                ny = min(floor_y, self.y() + self.vy)
                if ny >= floor_y:
                    self.vy = 0.0
                self.move(self.x(), int(ny))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_off = e.globalPosition().toPoint() - self.pos()
            self.vx, self.vy = 0.0, 0.0
        elif e.button() == Qt.RightButton:
            self.close()

    def mouseMoveEvent(self, e):
        if self.dragging:
            self.move(e.globalPosition().toPoint() - self.drag_off)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            was_drag = (e.globalPosition().toPoint() - self.drag_off - self.pos()).manhattanLength() > 4
            self.dragging = False
            if self.kind == "ball" and not was_drag:
                self.vx = random.choice([-6.5, 6.5])
                self.vy = -8.5
            self.clicked.emit(self)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2
        if self.kind == "treat":
            # Monochrome bone inside soft dark halo
            p.setPen(QPen(QColor("#0A0A0A"), 5, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(int(cx - 12), int(cy), int(cx + 12), int(cy))
            p.setBrush(QColor("#FFFFFF"))
            p.setPen(QPen(QColor("#0A0A0A"), 2.2))
            for dx, dy in [(-12, -5), (-12, 5), (12, -5), (12, 5)]:
                p.drawEllipse(QPointF(cx + dx, cy + dy), 5.5, 5.5)
            p.drawRoundedRect(QRectF(cx - 12, cy - 4.5, 24, 9), 3, 3)
        elif self.kind == "bed":
            p.setPen(QPen(QColor("#FFFFFF"), 2.4))
            p.setBrush(QColor("#141414"))
            p.drawRoundedRect(QRectF(4, h * 0.42, w - 8, h * 0.48), 12, 12)
            p.setBrush(QColor("#D8D8D8"))
            p.drawRoundedRect(QRectF(10, h * 0.48, w - 20, h * 0.28), 8, 8)
            draw_latex_drips(p, 10, h * 0.89, w - 20, QColor("#FFFFFF"))
        elif self.kind == "coffee":
            p.setPen(QPen(QColor("#FFFFFF"), 2.2))
            p.setBrush(QColor("#111111"))
            p.drawRoundedRect(QRectF(10, 16, w - 24, h - 22), 5, 5)
            p.drawArc(int(w - 18), 20, 11, 14, -90 * 16, 180 * 16)
            steam_dx = math.sin(self.age * 4) * 2
            p.setPen(QPen(QColor("#D8D8D8"), 1.8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx - 5, 13), QPointF(cx - 5 + steam_dx, 5))
            p.drawLine(QPointF(cx + 1, 13), QPointF(cx + 1 - steam_dx, 6))
        elif self.kind == "ball":
            p.setPen(QPen(QColor("#0A0A0A"), 2.5))
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QRectF(6, 6, w - 12, h - 12))
            p.setPen(QPen(QColor("#0A0A0A"), 2))
            p.drawArc(8, 8, w - 16, h - 16, 20 * 16, 110 * 16)
            p.drawArc(12, 14, w - 24, h - 28, 200 * 16, 120 * 16)
        elif self.kind == "shield":
            path = QPainterPath()
            path.moveTo(cx, 6)
            path.lineTo(w - 8, 13)
            path.quadTo(w - 8, h * 0.65, cx, h - 6)
            path.quadTo(8, h * 0.65, 8, 13)
            path.closeSubpath()
            up = Path("/sys/class/net/tun0").exists()
            p.setPen(QPen(QColor("#FFFFFF"), 2.5))
            p.setBrush(QColor("#E8E8E8") if up else QColor("#181818"))
            p.drawPath(path)
            p.setPen(QPen(QColor("#000000") if up else QColor("#B0B0B0"), 2.4))
            if up:
                p.drawLine(QPointF(cx - 6, cy), QPointF(cx - 1, cy + 5))
                p.drawLine(QPointF(cx - 1, cy + 5), QPointF(cx + 7, cy - 5))
            else:
                p.drawLine(QPointF(cx - 5, cy - 5), QPointF(cx + 5, cy + 5))
                p.drawLine(QPointF(cx + 5, cy - 5), QPointF(cx - 5, cy + 5))


class LatexRunnerDialog(QDialog):
    """60 FPS endless runner mini-game inspired by Byte's built-in desktop arcade."""

    def __init__(self, sprite: QPixmap, cfg: dict, t: dict, parent=None):
        super().__init__(parent)
        self.cfg, self.t = cfg, t
        self.setWindowTitle(t["game_title"])
        self.setFixedSize(620, 290)
        self.setStyleSheet(DIALOG_CSS)
        self.dog_pm = sprite.scaledToHeight(56, Qt.SmoothTransformation) if not sprite.isNull() else QPixmap()
        self.reset()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)
        self.timer.start(16)

    def reset(self):
        self.y = 0.0
        self.vy = 0.0
        self.jumps = 0
        self.speed = 5.4
        self.score = 0
        self.dead = False
        self.obstacles = [{"x": 580.0, "w": 24, "h": 34}]
        self.drip_seed = 0.0

    def jump(self):
        if self.dead:
            self.reset()
            return
        if self.jumps < 2:
            self.vy = 11.2 if self.jumps == 0 else 9.6
            self.jumps += 1

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Space, Qt.Key_Up, Qt.Key_W):
            self.jump()
        elif e.key() == Qt.Key_Escape:
            self.close()

    def mousePressEvent(self, _e):
        self.jump()

    def step(self):
        if not self.dead:
            self.vy -= 0.62
            self.y += self.vy
            if self.y <= 0.0:
                self.y = 0.0
                self.vy = 0.0
                self.jumps = 0
            self.speed = min(11.5, self.speed + 0.0022)
            self.drip_seed += self.speed
            for ob in self.obstacles:
                ob["x"] -= self.speed
            if self.obstacles and self.obstacles[0]["x"] + self.obstacles[0]["w"] < -10:
                self.obstacles.pop(0)
                self.score += 1
                if self.score > self.cfg.get("high_score", 0):
                    self.cfg["high_score"] = self.score
                    save_cfg(self.cfg)
            if not self.obstacles or self.obstacles[-1]["x"] < 340 - random.randint(0, 120):
                self.obstacles.append({
                    "x": 630.0 + random.randint(0, 70),
                    "w": random.randint(20, 34),
                    "h": random.randint(26, 48),
                })
            # Collision check
            dog_w = max(32, self.dog_pm.width() - 16) if not self.dog_pm.isNull() else 36
            dog_rect = QRectF(58, 224 - 50 - self.y, dog_w, 46)
            for ob in self.obstacles:
                ob_rect = QRectF(ob["x"] + 3, 224 - ob["h"] + 4, ob["w"] - 6, ob["h"] - 4)
                if dog_rect.intersects(ob_rect):
                    self.dead = True
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#0B0B0B"))
        # Subtle horizon and liquid-latex floor
        p.setPen(QPen(QColor("#F2F2F2"), 2))
        p.drawLine(0, 224, self.width(), 224)
        p.fillRect(0, 225, self.width(), 65, QColor("#151515"))
        draw_latex_drips(p, 16, 224, self.width() - 32, QColor("#E0E0E0"))
        # Obstacles (white latex spikes/puddles)
        for ob in self.obstacles:
            ox, ow, oh = ob["x"], ob["w"], ob["h"]
            path = QPainterPath()
            path.moveTo(ox, 224)
            path.quadraticCurveTo(ox + ow * 0.25, 224 - oh * 0.7, ox + ow * 0.5, 224 - oh)
            path.quadraticCurveTo(ox + ow * 0.75, 224 - oh * 0.7, ox + ow, 224)
            path.closeSubpath()
            p.setPen(QPen(QColor("#FFFFFF"), 1.8))
            p.setBrush(QColor("#EAEAEA"))
            p.drawPath(path)
        # Player sprite
        dy = int(224 - 56 - self.y)
        if not self.dog_pm.isNull():
            p.drawPixmap(50, dy, self.dog_pm)
        else:
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(54, dy + 10, 38, 42, 8, 8)
        # HUD
        p.setPen(QColor("#FFFFFF"))
        p.setFont(QFont("Monospace", 11, QFont.Bold))
        p.drawText(16, 26, self.t["score"].format(self.score, self.cfg.get("high_score", 0)))
        p.setPen(QColor("#A8A8A8"))
        p.setFont(QFont("Sans Serif", 9))
        msg = self.t["game_over"] if self.dead else self.t["game_hint"]
        p.drawText(16, 268, msg)


class PetSettingsDialog(QDialog):
    """Settings and custom pack manager inspired by Byte's SettingsMenu."""

    def __init__(self, pet_win, t: dict):
        super().__init__()
        self.pet, self.t = pet_win, t
        self.cfg = pet_win.cfg
        self.setWindowTitle(t["set_title"])
        self.setMinimumWidth(420)
        self.setStyleSheet(DIALOG_CSS)

        lay = QVBoxLayout(self)
        lay.setSpacing(12)
        form = QFormLayout()

        self.pack_box = QComboBox()
        for pid, pname, _ in list_packs(t):
            self.pack_box.addItem(pname, pid)
        idx = self.pack_box.findData(self.cfg["pack"])
        if idx >= 0:
            self.pack_box.setCurrentIndex(idx)
        form.addRow(t["pack"], self.pack_box)

        self.scale_sl = QSlider(Qt.Horizontal)
        self.scale_sl.setRange(60, 160)
        self.scale_sl.setValue(int(self.cfg["scale"] * 100))
        form.addRow(t["scale"], self.scale_sl)

        self.speed_sl = QSlider(Qt.Horizontal)
        self.speed_sl.setRange(50, 200)
        self.speed_sl.setValue(int(self.cfg["speed"] * 100))
        form.addRow(t["speed"], self.speed_sl)

        self.freq_box = QComboBox()
        for key, lbl in [("often", t["freq_often"]), ("normal", t["freq_normal"]),
                         ("rare", t["freq_rare"]), ("off", t["freq_off"])]:
            self.freq_box.addItem(lbl, key)
        fidx = self.freq_box.findData(self.cfg["bubble_freq"])
        if fidx >= 0:
            self.freq_box.setCurrentIndex(fidx)
        form.addRow(t["bubbles"], self.freq_box)
        lay.addLayout(form)

        self.grav_cb = QCheckBox(t["gravity"])
        self.grav_cb.setChecked(bool(self.cfg.get("gravity", True)))
        lay.addWidget(self.grav_cb)

        self.cur_cb = QCheckBox(t["cursor"])
        self.cur_cb.setChecked(bool(self.cfg.get("follow_cursor", False)))
        lay.addWidget(self.cur_cb)

        self.auto_cb = QCheckBox(t["autostart"])
        self.auto_cb.setChecked(self._is_autostart_enabled())
        lay.addWidget(self.auto_cb)

        stats = QLabel(t["stats"].format(
            pets=self.cfg.get("pets", 0),
            treats=self.cfg.get("treats", 0),
            naps=self.cfg.get("naps", 0),
            hi=self.cfg.get("high_score", 0),
        ))
        stats.setWordWrap(True)
        stats.setStyleSheet("color: #9C9C9C; font-size: 12px;")
        lay.addWidget(stats)

        row = QHBoxLayout()
        mods_btn = QPushButton(t["open_packs"])
        mods_btn.clicked.connect(self._open_packs)
        save_btn = QPushButton(t["save"])
        save_btn.setObjectName("primary")
        save_btn.clicked.connect(self._apply)
        row.addWidget(mods_btn)
        row.addStretch()
        row.addWidget(save_btn)
        lay.addLayout(row)

    def _is_autostart_enabled(self):
        if AUTOSTART_USER.exists():
            txt = AUTOSTART_USER.read_text(encoding="utf-8", errors="ignore")
            return "Hidden=true" not in txt
        return True

    def _open_packs(self):
        ensure_packs_dir(self.t)
        if shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", str(PACKS_DIR)], start_new_session=True)

    def _apply(self):
        self.cfg["pack"] = self.pack_box.currentData()
        self.cfg["scale"] = self.scale_sl.value() / 100.0
        self.cfg["speed"] = self.speed_sl.value() / 100.0
        self.cfg["bubble_freq"] = self.freq_box.currentData()
        self.cfg["gravity"] = self.grav_cb.isChecked()
        self.cfg["follow_cursor"] = self.cur_cb.isChecked()
        save_cfg(self.cfg)
        try:
            AUTOSTART_USER.parent.mkdir(parents=True, exist_ok=True)
            AUTOSTART_USER.write_text(
                "[Desktop Entry]\nType=Application\nName=PurOS Pet\nExec=puros-pet\n"
                f"Hidden={'false' if self.auto_cb.isChecked() else 'true'}\n"
                f"X-GNOME-Autostart-enabled={'true' if self.auto_cb.isChecked() else 'false'}\n",
                encoding="utf-8",
            )
        except OSError:
            pass
        self.pet.reload_sprites()
        self.accept()


class PetWindow(QWidget):
    """Autonomous interactive PurOS desktop companion with liquid-latex feedback."""

    PAD_TOP = 34
    PAD_SIDE = 18
    PAD_BOT = 8

    def __init__(self, lang: str):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.lang = lang
        self.t = T.get(lang, T["en"])
        self.cfg = load_cfg()
        ensure_packs_dir(self.t)

        self.bubble = LatexBubble()
        self.items: list[ItemWindow] = []
        self.particles: list[dict] = []

        self.sprites: dict[str, dict[int, QPixmap]] = {}
        self.base_h = 112
        self.facing = 1
        self.state = "idle"
        self.state_until = time.monotonic() + 3.0
        self.next_bubble_at = time.monotonic() + 18.0
        self.zoomies_until = 0.0
        self.vy = 0.0
        self.tick = 0
        self.dragging = False
        self.drag_off = QPoint()
        self.press_pos = QPoint()
        self.moved_on_drag = False
        self.target_item: ItemWindow | None = None

        self.reload_sprites()
        work = self._work_area()
        self.move(work.right() - self.width() - 60, work.bottom() - self.height())
        self.show()

        self.loop = QTimer(self)
        self.loop.timeout.connect(self._step)
        self.loop.start(25)

        QTimer.singleShot(2500, lambda: self.say_random("phrases_idle", force=True))

    def _work_area(self) -> QRect:
        scr = QApplication.screenAt(self.geometry().center()) or QApplication.primaryScreen()
        return scr.availableGeometry() if scr else QRect(0, 0, 1280, 720)

    def reload_sprites(self):
        packs = {pid: pdir for pid, _, pdir in list_packs(self.t)}
        pack_dir = packs.get(self.cfg.get("pack", "dog"), SHARE / "mascots")
        if not pack_dir.exists():
            pack_dir = SHARE / "mascots"
        target_h = int(112 * float(self.cfg.get("scale", 1.0)))
        self.base_h = target_h

        def pick(*names):
            for n in names:
                f = pack_dir / n
                if f.is_file():
                    return f
            return SHARE / "mascots/wave.png"

        mapping = {
            "idle": pick("wave.png", "idle.png"),
            "drag": pick("grr.png", "drag.png", "wave.png"),
            "sleep": pick("timer.png", "sleep.png", "wave.png"),
        }
        self.sprites.clear()
        max_w, max_h = 80, target_h
        for key, path in mapping.items():
            pm_r = trim_and_scale(path, target_h)
            pm_l = pm_r.transformed(QTransform().scale(-1, 1), Qt.SmoothTransformation)
            self.sprites[key] = {1: pm_r, -1: pm_l}
            max_w = max(max_w, pm_r.width())
            max_h = max(max_h, pm_r.height())
        self.resize(max_w + self.PAD_SIDE * 2, max_h + self.PAD_TOP + self.PAD_BOT)
        work = self._work_area()
        if self.y() + self.height() > work.bottom():
            self.move(self.x(), work.bottom() - self.height())

    def say(self, text: str, ms: int = 4600):
        if self.cfg.get("bubble_freq") == "off":
            return
        self.bubble.speak(text, ms)
        bx = self.x() + (self.width() - self.bubble.width()) // 2
        by = max(self._work_area().top() + 4, self.y() - self.bubble.height() + 18)
        self.bubble.move(bx, by)

    def say_random(self, key: str, force: bool = False):
        if not force and self.cfg.get("bubble_freq") == "off":
            return
        opts = self.t.get(key) or []
        if opts:
            self.say(random.choice(opts))

    def spawn_particles(self, kind: str, count: int = 6):
        cx = self.width() / 2
        for _ in range(count):
            self.particles.append({
                "kind": kind,
                "x": cx + random.uniform(-24, 24),
                "y": float(self.PAD_TOP + random.uniform(-4, 18)),
                "vx": random.uniform(-1.1, 1.1),
                "vy": random.uniform(-2.1, -0.8),
                "life": 1.0,
            })

    def pat(self):
        self.cfg["pets"] = int(self.cfg.get("pets", 0)) + 1
        save_cfg(self.cfg)
        self.state = "happy"
        self.state_until = time.monotonic() + 2.4
        self.spawn_particles("heart", 7)
        self.say_random("phrases_pat", force=True)

    def spawn_item(self, kind: str):
        work = self._work_area()
        ix = min(max(work.left() + 40, self.x() + random.randint(-180, 180)), work.right() - 80)
        iy = max(work.top() + 60, self.y() - 90)
        item = ItemWindow(kind, QPoint(ix, iy))
        if kind == "ball":
            item.vx = random.choice([-5.0, 5.0])
            item.vy = -5.0
        item.destroyed.connect(lambda _=None, it=item: self._drop_item_ref(it))
        self.items.append(item)
        if kind == "shield":
            up = Path("/sys/class/net/tun0").exists()
            self.say(self.t["vpn_on"] if up else self.t["vpn_off"], 5500)
        else:
            self.state = "seek"
            self.target_item = item
            self.state_until = time.monotonic() + 14.0

    def _drop_item_ref(self, item):
        if item in self.items:
            self.items.remove(item)
        if self.target_item is item:
            self.target_item = None

    def clear_items(self):
        for it in list(self.items):
            it.close()
        self.items.clear()
        self.target_item = None

    def open_game(self):
        dlg = LatexRunnerDialog(self.sprites["idle"][1], self.cfg, self.t, self)
        dlg.exec()

    def open_settings(self):
        dlg = PetSettingsDialog(self, self.t)
        dlg.exec()

    def show_menu(self, global_pos: QPoint | None = None):
        menu = QMenu()
        menu.setStyleSheet(MENU_CSS)
        a_pat = QAction(self.t["pat"], menu)
        a_pat.triggered.connect(self.pat)
        menu.addAction(a_pat)

        sub = QMenu(self.t["spawn"], menu)
        sub.setStyleSheet(MENU_CSS)
        for kind in ("treat", "bed", "coffee", "ball", "shield"):
            act = QAction(self.t[kind], sub)
            act.triggered.connect(lambda _=False, k=kind: self.spawn_item(k))
            sub.addAction(act)
        menu.addMenu(sub)

        a_game = QAction(self.t["game"], menu)
        a_game.triggered.connect(self.open_game)
        menu.addAction(a_game)

        a_speak = QAction(self.t["speak"], menu)
        a_speak.triggered.connect(lambda: self.say_random("phrases_idle", force=True))
        menu.addAction(a_speak)

        a_zoom = QAction(self.t["zoomies"], menu)
        a_zoom.triggered.connect(self._start_zoomies)
        menu.addAction(a_zoom)

        if self.state == "sleep":
            a_sleep = QAction(self.t["wake"], menu)
            a_sleep.triggered.connect(lambda: self._set_state("idle", 4.0))
        else:
            a_sleep = QAction(self.t["sleep"], menu)
            a_sleep.triggered.connect(lambda: self._enter_sleep(18.0))
        menu.addAction(a_sleep)

        menu.addSeparator()
        if self.items:
            a_clr = QAction(self.t["clear_items"], menu)
            a_clr.triggered.connect(self.clear_items)
            menu.addAction(a_clr)

        a_set = QAction(self.t["settings"], menu)
        a_set.triggered.connect(self.open_settings)
        menu.addAction(a_set)

        a_quit = QAction(self.t["quit"], menu)
        a_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(a_quit)

        menu.exec(global_pos or self.mapToGlobal(QPoint(self.width() // 2, self.height() // 2)))

    def _start_zoomies(self):
        self.zoomies_until = time.monotonic() + 12.0
        self._set_state("walk", 12.0)
        self.say_random("phrases_coffee", force=True)

    def _set_state(self, st: str, dur: float):
        self.state = st
        self.state_until = time.monotonic() + dur

    def _enter_sleep(self, dur: float):
        self.cfg["naps"] = int(self.cfg.get("naps", 0)) + 1
        save_cfg(self.cfg)
        self._set_state("sleep", dur)
        self.spawn_particles("zzz", 3)

    def _interact_item(self, item: ItemWindow):
        k = item.kind
        if k == "treat":
            self.cfg["treats"] = int(self.cfg.get("treats", 0)) + 1
            save_cfg(self.cfg)
            self.spawn_particles("heart", 8)
            self.say_random("phrases_treat", force=True)
            item.close()
            self._set_state("happy", 2.5)
        elif k == "coffee":
            self.spawn_particles("star", 8)
            self.zoomies_until = time.monotonic() + 15.0
            self.say_random("phrases_coffee", force=True)
            item.close()
            self._set_state("walk", 12.0)
        elif k == "bed":
            self.say_random("phrases_bed", force=True)
            self._enter_sleep(24.0)
            self.target_item = None
        elif k == "ball":
            item.vx = self.facing * 7.5
            item.vy = -8.5
            self.spawn_particles("star", 4)
            self.say_random("phrases_ball")
            self._set_state("walk", 5.0)
            self.target_item = None
        elif k == "shield":
            self._set_state("idle", 4.0)
            self.target_item = None

    def _check_battery(self):
        for bat in Path("/sys/class/power_supply").glob("BAT*"):
            try:
                cap = int((bat / "capacity").read_text().strip())
                st = (bat / "status").read_text().strip().lower()
                if cap <= 20 and st == "discharging":
                    self.say(self.t["bat_low"].format(cap), 6000)
                    return True
            except (OSError, ValueError):
                pass
        return False

    def _step(self):
        self.tick += 1
        now = time.monotonic()
        work = self._work_area()

        # Prune closed items and step item physics
        self.items = [it for it in self.items if it.isVisible()]
        for it in self.items:
            it.step_physics(work)

        # Update floating particles
        for pt in list(self.particles):
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["life"] -= 0.024
            if pt["life"] <= 0:
                self.particles.remove(pt)

        if self.state == "sleep" and self.tick % 48 == 0:
            self.spawn_particles("zzz", 1)

        # Ambient speech bubbles
        if now >= self.next_bubble_at and not self.dragging:
            freq = self.cfg.get("bubble_freq", "normal")
            gap = {"often": 22, "normal": 52, "rare": 110}.get(freq, 99999)
            self.next_bubble_at = now + gap + random.randint(0, 18)
            if freq != "off" and not self._check_battery() and self.state != "sleep":
                self.say_random("phrases_idle")

        # Keep speech bubble anchored cleanly above dog
        if self.bubble.isVisible():
            bx = self.x() + (self.width() - self.bubble.width()) // 2
            by = max(work.top() + 4, self.y() - self.bubble.height() + 18)
            self.bubble.move(bx, by)

        if self.dragging:
            self.update()
            return

        # Gravity drop to screen floor
        floor_y = work.bottom() - self.height()
        if self.cfg.get("gravity", True) and self.y() < floor_y:
            self.vy += 0.65
            ny = min(floor_y, self.y() + self.vy)
            if ny >= floor_y:
                self.vy = 0.0
            self.move(self.x(), int(ny))

        # Seek active item if any non-sleeping attraction
        if self.state != "sleep" and (not self.target_item or not self.target_item.isVisible()):
            for it in self.items:
                if it.kind in ("treat", "coffee", "ball", "bed"):
                    self.target_item = it
                    self.state = "seek"
                    self.state_until = now + 12.0
                    break

        spd = 2.6 * float(self.cfg.get("speed", 1.0)) * (1.75 if now < self.zoomies_until else 1.0)
        if self.state == "seek" and self.target_item and self.target_item.isVisible():
            my_cx = self.x() + self.width() / 2
            tx = self.target_item.center_pos().x()
            dx = tx - my_cx
            if abs(dx) < 28 and abs((self.y() + self.height()) - (self.target_item.y() + self.target_item.height())) < 46:
                self._interact_item(self.target_item)
            else:
                self.facing = 1 if dx >= 0 else -1
                nx = max(work.left(), min(work.right() - self.width(), self.x() + self.facing * spd * 1.2))
                self.move(int(nx), self.y())
        elif self.state == "walk":
            if self.cfg.get("follow_cursor", False) and random.random() < 0.04:
                cur_x = self.cursor().pos().x()
                self.facing = 1 if cur_x >= self.x() + self.width() / 2 else -1
            nx = self.x() + self.facing * spd
            if nx <= work.left():
                nx = work.left()
                self.facing = 1
            elif nx >= work.right() - self.width():
                nx = work.right() - self.width()
                self.facing = -1
            self.move(int(nx), self.y())

        # Transition autonomous states
        if now >= self.state_until:
            roll = random.random()
            if roll < 0.48:
                if random.random() < 0.4:
                    self.facing *= -1
                self._set_state("walk", random.uniform(3.0, 7.5))
            elif roll < 0.85:
                self._set_state("idle", random.uniform(2.5, 6.0))
            else:
                self._enter_sleep(random.uniform(7.0, 14.0))

        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.dragging = True
            self.moved_on_drag = False
            self.press_pos = e.globalPosition().toPoint()
            self.drag_off = self.press_pos - self.pos()
            self.vy = 0.0
            if random.random() < 0.45:
                self.say_random("phrases_drag")
        elif e.button() == Qt.RightButton:
            self.show_menu(e.globalPosition().toPoint())

    def mouseMoveEvent(self, e):
        if self.dragging:
            gp = e.globalPosition().toPoint()
            if (gp - self.press_pos).manhattanLength() > 5:
                self.moved_on_drag = True
            self.move(gp - self.drag_off)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.dragging = False
            if not self.moved_on_drag:
                self.pat()
            else:
                self._set_state("idle", 2.0)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.pat()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        pose = "drag" if self.dragging else ("sleep" if self.state == "sleep" else "idle")
        pm = self.sprites.get(pose, self.sprites["idle"]).get(self.facing, self.sprites["idle"][1])
        if pm.isNull():
            return

        # Subtle procedural squash/stretch & hop cadence
        sx, sy, dy_off = 1.0, 1.0, 0.0
        if self.state in ("walk", "seek") and not self.dragging:
            phase = self.tick * 0.36
            dy_off = -abs(math.sin(phase)) * 6.0
            sy = 1.0 + math.sin(phase * 2) * 0.03
            sx = 1.0 - math.sin(phase * 2) * 0.02
        elif self.state == "happy":
            dy_off = -abs(math.sin(self.tick * 0.42)) * 8.0
        elif self.state == "idle":
            sy = 1.0 + math.sin(self.tick * 0.12) * 0.02

        draw_w = pm.width() * sx
        draw_h = pm.height() * sy
        dx = (self.width() - draw_w) / 2
        dy = self.height() - self.PAD_BOT - draw_h + dy_off

        # Soft floor shadow when near ground
        if not self.dragging:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 75))
            p.drawEllipse(QRectF(dx + draw_w * 0.16, self.height() - self.PAD_BOT - 5, draw_w * 0.68, 9))

        p.save()
        if self.dragging:
            cx, cy = self.width() / 2, self.height() / 2
            p.translate(cx, cy)
            p.rotate(math.sin(self.tick * 0.35) * 6.0)
            p.translate(-cx, -cy)
        p.drawPixmap(QRectF(dx, dy, draw_w, draw_h), pm, QRectF(pm.rect()))
        p.restore()

        # Monochrome particles (hearts, zzz, stars)
        for pt in self.particles:
            alpha = max(0, min(255, int(pt["life"] * 255)))
            p.setPen(QColor(255, 255, 255, alpha))
            p.setFont(QFont("Sans Serif", 11, QFont.Bold))
            sym = {"heart": "♥", "zzz": "Z", "star": "✦"}.get(pt["kind"], "•")
            p.drawText(int(pt["x"]), int(pt["y"]), sym)


def ping_existing(cmd: str) -> bool:
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(250):
        sock.write(cmd.encode("utf-8"))
        sock.waitForBytesWritten(250)
        sock.disconnectFromServer()
        return True
    return False


def main():
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return 0
    if Path("/run/archiso").exists() and "--live" not in sys.argv:
        # Available manually via menu, skip autostart during live ISO installer
        if "--autostart" in sys.argv:
            return 0

    app = QApplication(sys.argv)
    app.setApplicationName("puros-pet")
    app.setDesktopFileName("puros-pet")
    app.setWindowIcon(QIcon.fromTheme("puros-pet", QIcon(str(SHARE / "puros-logo.png"))))
    app.setQuitOnLastWindowClosed(False)

    if "--autostart" not in sys.argv and ping_existing("menu"):
        return 0

    QLocalServer.removeServer(SERVER_NAME)
    srv = QLocalServer()
    srv.listen(SERVER_NAME)

    pet = PetWindow(ui_lang())

    def on_conn():
        conn = srv.nextPendingConnection()
        if conn and conn.waitForReadyRead(200):
            msg = bytes(conn.readAll()).decode("utf-8", errors="ignore")
            if msg == "menu":
                pet.show_menu()
            elif msg == "pat":
                pet.pat()
            conn.close()

    srv.newConnection.connect(on_conn)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
