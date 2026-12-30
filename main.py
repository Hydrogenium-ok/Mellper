import sys
import os
import re
import math
import json
import time
import wave
import random
import shutil
import signal
import shlex
import difflib
import tempfile
import traceback
import threading
import subprocess
import webbrowser
import urllib.request
import urllib.error
import urllib.parse
import datetime
import asyncio
import copy

import numpy as np
import cv2
import sounddevice as sd
import speech_recognition as sr

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QMenu, QInputDialog,
    QDialog, QFormLayout, QLineEdit, QComboBox, QDialogButtonBox, QSystemTrayIcon,
    QDoubleSpinBox, QCheckBox, QPushButton, QFrame, QScrollArea, QWidgetAction,
    QSizePolicy, QListWidget, QListWidgetItem, QStackedWidget, QSlider,
    QPlainTextEdit, QGridLayout, QFileDialog, QMessageBox, QSizeGrip,
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QObject, QRect, QRectF, QEvent, QSize, QPoint,
    QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup,
)
from PyQt6.QtGui import (
    QImage, QPixmap, QAction, QActionGroup, QIcon, QPainter, QColor, QPen, QFont,
    QMovie, QTransform, QCursor, QBrush,
)


def _resource_dir():
    """Папка встроенных ресурсов (assets/mascot.png и т.п.).

    В PyInstaller-сборке это sys._MEIPASS (временная папка распаковки),
    при запуске из исходников — папка со скриптом.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def _data_dir():
    """Папка изменяемых файлов: config.json, memes.json, videos/.

    В PyInstaller-сборке — директория исполняемого файла, чтобы настройки
    и видео сохранялись рядом с Mellper.exe / Mellper.app и переживали
    пересборку. При запуске из исходников — папка со скриптом.
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


RESOURCE_DIR = _resource_dir()
BASE_DIR = _data_dir()


def resource_path(*parts):
    """Путь к встроенному ресурсу (assets/...), в т.ч. внутри PyInstaller."""
    return os.path.join(RESOURCE_DIR, *parts)


# --- Shimeji-режим и приветствие -------------------------------------------
DEFAULT_GREETING_VIDEO = "videos/08.mp4"
DEFAULT_GREETING_TEXT = "Здорово, братишка! Суета на месте, я на связи"
DEFAULT_WALK_SPEED = 80.0      # пикселей в секунду
DEFAULT_BOTTOM_OFFSET = 48     # отступ маскота от нижней границы рабочей области, px
BASE_HEIGHT = 220               # базовая высота скина в пикселях (до применения video_scale)
GRAVITY = 2200.0               # пикселей в секунду^2 (для броска/падения)
BOUNCE_RESTITUTION = 0.45      # лёгкий отскок от нижней границы
SHIMEJI_STATES = ("IDLE", "WALK_LEFT", "WALK_RIGHT")

# --- Палитра Catppuccin Mocha / Tokyo Night --------------------------------
UI_BG = "#1e1e2e"            # base — фон карточек и окон
UI_BG_ALT = "#181825"        # mantle — поля ввода и вложенные блоки
UI_BG_DARK = "#11111b"       # crust — тёмный текст на акцентных кнопках
UI_BORDER = "#313244"        # surface0 — мягкая обводка
UI_BORDER_HOVER = "#45475a"  # surface1
UI_TEXT = "#cdd6f4"
UI_SUBTEXT = "#a6adc8"
UI_ACCENT = "#89b4fa"        # лавандово-голубой акцент
UI_ACCENT_HOVER = "#b4befe"
UI_MAUVE = "#cba6f7"
UI_RED = "#f38ba8"

SETTINGS_QSS = """
QDialog { background: transparent; }
QFrame#panel {
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 20px;
}
QLabel {
    color: #cdd6f4;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
    background: transparent;
}
QLabel#logoBadge {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #89b4fa, stop:1 #cba6f7);
    color: #11111b;
    font-size: 21px;
    font-weight: 900;
    border-radius: 12px;
    min-width: 42px; max-width: 42px;
    min-height: 42px; max-height: 42px;
}
QLabel#titleLabel { color: #cdd6f4; font-size: 21px; font-weight: 900; letter-spacing: 2.5px; }
QLabel#subtitleLabel { color: #a6adc8; font-size: 12px; letter-spacing: 0.3px; }
QLabel#sectionLabel { color: #89b4fa; font-size: 12px; font-weight: 800; letter-spacing: 1.2px; }
QLabel#cardDot { color: #cba6f7; font-size: 12px; }
QLabel#fieldLabel { color: #a6adc8; font-size: 12px; }
QLabel#groupLabel { color: #cba6f7; font-size: 11px; font-weight: 800; letter-spacing: 0.9px; padding-top: 6px; }
QLabel#hintLabel { color: #a6adc8; font-size: 11px; }
QLabel#noteLabel {
    color: #a6adc8;
    font-size: 11px;
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 10px;
    padding: 9px 12px;
}
QFrame#divider { background-color: #313244; max-height: 1px; min-height: 1px; border: none; }
QFrame#card {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 14px;
}
QScrollArea { background: transparent; border: none; }
QWidget#content { background: transparent; }
QLineEdit, QComboBox, QDoubleSpinBox {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 10px;
    padding: 7px 11px;
    selection-background-color: #89b4fa;
    selection-color: #11111b;
    min-height: 18px;
}
QLineEdit:hover, QComboBox:hover, QDoubleSpinBox:hover { border-color: #45475a; }
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus { border: 1px solid #89b4fa; }
QLineEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled { color: #6c7086; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox::down-arrow {
    image: none; width: 0; height: 0;
    border-left: 5px solid transparent; border-right: 5px solid transparent;
    border-top: 6px solid #89b4fa;
}
QComboBox QAbstractItemView {
    background-color: #181825; color: #cdd6f4;
    border: 1px solid #45475a; border-radius: 10px;
    selection-background-color: #89b4fa; selection-color: #11111b;
    outline: none; padding: 4px;
}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    width: 20px; background-color: #313244; border: none; border-radius: 5px; margin: 2px;
}
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover { background-color: #45475a; }
QDoubleSpinBox::up-arrow {
    image: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-bottom: 5px solid #89b4fa;
}
QDoubleSpinBox::down-arrow {
    image: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 5px solid #89b4fa;
}
QCheckBox { color: #cdd6f4; spacing: 9px; background: transparent; font-size: 12px; }
QCheckBox::indicator {
    width: 18px; height: 18px; border-radius: 5px;
    border: 1px solid #45475a; background-color: #181825;
}
QCheckBox::indicator:hover { border-color: #89b4fa; }
QCheckBox::indicator:checked { background-color: #89b4fa; border-color: #89b4fa; }
QPushButton {
    background-color: #313244; color: #cdd6f4;
    border: 1px solid #45475a; border-radius: 10px;
    padding: 9px 22px; font-weight: 700; min-width: 96px;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
}
QPushButton:hover { background-color: #45475a; border-color: #89b4fa; color: #cdd6f4; }
QPushButton:pressed { background-color: #585b70; }
QPushButton#primaryButton { background-color: #89b4fa; color: #11111b; border: 1px solid #89b4fa; }
QPushButton#primaryButton:hover { background-color: #b4befe; border-color: #b4befe; color: #11111b; }
QPushButton#primaryButton:pressed { background-color: #74a8f0; border-color: #74a8f0; color: #11111b; }
QPushButton#closeButton {
    background: transparent; border: none; color: #a6adc8;
    font-size: 16px; font-weight: 700; padding: 5px 10px; min-width: 0;
    border-radius: 8px;
}
QPushButton#closeButton:hover { color: #f38ba8; background-color: #313244; }
QPushButton#closeButton:pressed { background-color: #45475a; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }
QScrollBar::handle:vertical { background: #313244; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #89b4fa; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

/* --- Этап 2: боковое меню вкладок настроек и новые поля --- */
QListWidget#settingsNav {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 14px;
    outline: none;
    padding: 7px;
    color: #a6adc8;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
    font-weight: 700;
}
QListWidget#settingsNav::item {
    color: #a6adc8;
    padding: 10px 10px;
    border-radius: 10px;
    margin: 2px 0;
    border: 1px solid transparent;
}
QListWidget#settingsNav::item:hover { background-color: #1e1e2e; color: #cdd6f4; }
QListWidget#settingsNav::item:selected {
    background-color: #313244;
    color: #b4befe;
    border: 1px solid #89b4fa;
}
QStackedWidget#settingsPages { background: transparent; }
QPlainTextEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 10px;
    padding: 7px 9px;
    selection-background-color: #89b4fa;
    selection-color: #11111b;
    font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;
    font-size: 12px;
}
QPlainTextEdit:focus { border: 1px solid #89b4fa; }
QSlider::groove:horizontal {
    height: 6px;
    background: #313244;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #89b4fa, stop:1 #cba6f7);
    border-radius: 3px;
}
QSlider::handle:horizontal {
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
    background: #cdd6f4;
    border: 2px solid #89b4fa;
}
QSlider::handle:horizontal:hover { background: #ffffff; border-color: #b4befe; }
QLabel#valueLabel { color: #89b4fa; font-size: 12px; font-weight: 800; min-width: 48px; }
QLabel#testResult { color: #a6adc8; font-size: 11px; }
QLabel#testResult[state="ok"] { color: #a6e3a1; }
QLabel#testResult[state="error"] { color: #f38ba8; }
QFrame#skinCard {
    background-color: #181825;
    border: 1.5px solid #313244;
    border-radius: 14px;
}
QFrame#skinCard:hover { border-color: #45475a; background-color: #1e1e2e; }
QFrame#skinCard[selected="true"] {
    border: 2px solid #89b4fa;
    background-color: #1e1e2e;
}
QFrame#skinCard[animated="true"] QLabel#skinBadge { color: #cba6f7; }
QFrame#skinCard[animated="false"] QLabel#skinBadge { color: #a6e3a1; }
QLabel#skinBadge { font-size: 10px; font-weight: 800; letter-spacing: 0.4px; }
QLabel#skinName { color: #cdd6f4; font-size: 12px; font-weight: 800; }
QLabel#skinPreview { background-color: #11111b; border-radius: 10px; }
QPushButton#smallButton { padding: 6px 14px; min-width: 0; font-size: 12px; }
QPushButton#accentButton {
    background-color: #313244; color: #cba6f7; border: 1px solid #cba6f7;
    padding: 7px 16px; min-width: 0; font-size: 12px;
}
QPushButton#accentButton:hover { background-color: #45475a; border-color: #f5c2e7; color: #f5c2e7; }
QListWidget#skinGallery { background: transparent; border: none; outline: none; }
QListWidget#skinGallery::item { border: none; background: transparent; }
"""


def bubble_stylesheet(opacity=0.94):
    """QSS облачка с настраиваемой прозрачностью фона (0.0–1.0)."""
    try:
        alpha = int(max(0.0, min(1.0, float(opacity))) * 255)
    except (TypeError, ValueError):
        alpha = 240
    return f"""
QFrame#speechBubble {{
    background-color: rgba(30, 30, 46, {alpha});
    border: 1.5px solid #89b4fa;
    border-radius: 16px;
}}
QLabel#bubbleBadge {{
    background-color: rgba(203, 166, 247, 40);
    color: #cba6f7;
    border: none;
    border-radius: 8px;
    padding: 2px 9px;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.6px;
}}
QLabel#bubbleText {{
    background: transparent;
    border: none;
    color: #cdd6f4;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
    font-weight: 500;
}}
"""


BUBBLE_QSS = bubble_stylesheet(0.94)

MENU_QSS = """
QMenu {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 12px;
    padding: 7px;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
}
QMenu::item {
    padding: 8px 26px 8px 14px;
    border-radius: 8px;
    background: transparent;
    color: #cdd6f4;
}
QMenu::item:selected { background-color: #89b4fa; color: #11111b; }
QMenu::item:disabled { color: #6c7086; }
QMenu::separator { height: 1px; background-color: #313244; margin: 6px 8px; }
QMenu::indicator {
    width: 14px; height: 14px;
    border-radius: 4px;
    border: 1px solid #45475a;
    background-color: #181825;
}
QMenu::indicator:checked { background-color: #89b4fa; border-color: #89b4fa; }
"""

# Для меню с отмечаемыми пунктами (чекбоксы/радио) — место под индикатор слева.
MENU_CHECKABLE_QSS = MENU_QSS + """
QMenu::item { padding-left: 36px; }
"""


def style_menu(menu, checkable=False):
    """Единый тёмный стиль QMenu со скруглёнными углами и прозрачным фоном."""
    menu.setStyleSheet(MENU_CHECKABLE_QSS if checkable else MENU_QSS)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    menu.setWindowFlags(
        menu.windowFlags()
        | Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.NoDropShadowWindowHint
    )
    return menu


def add_menu_header(menu, text="✦ MELLPER v1.0"):
    """Некликабельный стилизованный заголовок в самом верху QMenu."""
    header = QLabel(text, menu)
    header.setObjectName("menuHeader")
    header.setStyleSheet("""
        QLabel#menuHeader {
            color: #cba6f7;
            background: transparent;
            font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 1.2px;
            padding: 8px 10px 6px 12px;
        }
    """)
    header.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    action = QWidgetAction(menu)
    action.setDefaultWidget(header)
    action.setEnabled(False)
    menu.addAction(action)
    menu.addSeparator()
    return action


def list_video_files():
    """Все видео из папки videos/ в виде относительных путей 'videos/xx.mp4'."""
    video_dir = resolve_path("videos")
    result = []
    if os.path.isdir(video_dir):
        for name in sorted(os.listdir(video_dir)):
            if name.lower().endswith((".mp4", ".webm", ".mov", ".avi", ".mkv")):
                result.append(f"videos/{name}")
    return result


def load_mascot_pixmap(height=56):
    """Загружает assets/mascot.png: убирает зелёный хромакей, обрезает по альфе
    и масштабирует до заданной высоты с сохранением пропорций.
    Возвращает пустой QPixmap, если файла нет или его не удалось прочитать."""
    # Сначала ищем встроенный ресурс (PyInstaller _MEIPASS), затем рядом с данными.
    path = resource_path("assets", "mascot.png")
    if not os.path.isfile(path):
        path = os.path.join(BASE_DIR, "assets", "mascot.png")
    if not os.path.isfile(path):
        return QPixmap()
    try:
        data = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    except Exception:
        img = None
    if img is None or img.size == 0:
        return QPixmap()

    b, g, r = cv2.split(img.astype(np.int16))
    # Ярко-зелёный хромакей: зелёный канал сильно доминирует над красным и синим.
    dominance = g - np.maximum(r, b)
    # Мягкая альфа: чисто зелёные пиксели (в т.ч. остатки между руками и ногами)
    # становятся прозрачными, а полузелёная кромка — полупрозрачной.
    alpha = np.clip((60 - dominance) * (255.0 / 45.0), 0, 255).astype(np.uint8)

    # Убираем мелкие островки-артефакты, оставляя только значимые части маскота.
    num, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0).astype(np.uint8), 8)
    if num > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        keep = np.where(areas >= max(16, areas.max() * 0.02))[0] + 1
        alpha[~np.isin(labels, keep)] = 0

    # Убираем зелёный оттенок (despill) на полупрозрачной кромке.
    g_clean = np.minimum(g, np.maximum(r, b)).astype(np.uint8)
    bgra = np.dstack([b.astype(np.uint8), g_clean, r.astype(np.uint8), alpha])
    rgba = cv2.cvtColor(bgra, cv2.COLOR_BGRA2RGBA)

    ys, xs = np.where(alpha > 0)
    if xs.size == 0:
        return QPixmap()
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    crop = rgba[y0:y1, x0:x1]
    ch, cw = crop.shape[:2]
    new_h = max(1, int(height))
    new_w = max(1, int(round(cw * new_h / ch)))
    crop = cv2.resize(crop, (new_w, new_h), interpolation=cv2.INTER_AREA)
    crop = np.ascontiguousarray(crop)
    qimg = QImage(
        crop.data, new_w, new_h, new_w * 4, QImage.Format.Format_RGBA8888
    ).copy()
    return QPixmap.fromImage(qimg)


def make_badge_icon(size=64):
    """Резервная иконка: лавандово-голубой квадрат с буквой M."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    scale = size / 64.0
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(UI_ACCENT))
    painter.drawRoundedRect(QRectF(4 * scale, 4 * scale, 56 * scale, 56 * scale),
                            14 * scale, 14 * scale)
    painter.setPen(QPen(QColor(UI_BG_DARK)))
    painter.setFont(QFont("DejaVu Sans", max(8, int(30 * scale)), QFont.Weight.Black))
    painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, "M")
    painter.end()
    return pixmap


def make_tray_icon():
    """Иконка приложения/трея: маскот из assets/mascot.png или резервный бейдж M."""
    mascot = load_mascot_pixmap(64)
    if mascot.isNull():
        return QIcon(make_badge_icon(64))
    return QIcon(mascot)


def resolve_path(path):
    """Путь относительно папки данных (config.json, memes.json, videos/).

    Работает из любого каталога и в PyInstaller-сборке (директория exe).
    """
    path = str(path or "")
    if not path or os.path.isabs(path):
        return path
    return os.path.join(BASE_DIR, path)


# --- Скины персонажа ---------------------------------------------------------
def list_skins():
    """Сканирует папки skins/*/skin.json (в данных, затем во встроенных ресурсах).

    Возвращает список словарей с метаданными; в каждый добавляется служебный
    ключ `_dir` — абсолютный путь к папке скина.
    """
    skins = []
    seen = set()
    roots = [resolve_path("skins"), resource_path("skins")]
    for root in roots:
        if not os.path.isdir(root):
            continue
        try:
            entries = sorted(os.listdir(root))
        except OSError:
            continue
        for entry in entries:
            skin_dir = os.path.join(root, entry)
            meta_path = os.path.join(skin_dir, "skin.json")
            if not os.path.isfile(meta_path):
                continue
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
            except Exception as e:
                print(f"[Скин] Не удалось прочитать {meta_path}: {e}")
                continue
            if not isinstance(meta, dict):
                continue
            skin_id = str(meta.get("id") or entry).strip() or entry
            if skin_id in seen:
                continue
            meta = dict(meta)
            meta["id"] = skin_id
            meta["_dir"] = skin_dir
            skins.append(meta)
            seen.add(skin_id)
    return skins


def skin_asset_path(skin, key="file", fallback="preview.png"):
    """Путь к файлу внутри папки скина (защита от выхода за пределы папки)."""
    name = skin.get(key) or fallback
    base = os.path.abspath(skin.get("_dir") or resolve_path(os.path.join("skins", str(skin.get("id") or ""))))
    path = os.path.abspath(os.path.join(base, str(name)))
    if os.path.commonpath([base, path]) != base:
        path = os.path.join(base, fallback)
    return path


# Краткий точный словарь всех 30 видео из memes.json для LLM-роутера.
MEME_DESCRIPTIONS = {
    "videos/01.mp4": "Фоллбэк/чат: нейтральная лодочка для дерзкого текстового ответа (по умолчанию).",
    "videos/02.mp4": "Явная похвала/успех: задача выполнена, «молодец», «красавчик», «получилось», «работает».",
    "videos/03.mp4": "Голод/усталость: «хочу есть», «устал», «надо отдохнуть».",
    "videos/04.mp4": "Поддержка/успокоение: «всё будет хорошо», «точно надёжно?», тревога.",
    "videos/05.mp4": "Отказ: «нет», «не буду», «не хочу», «ни за что».",
    "videos/06.mp4": "Пофигизм: «похуй», «пофиг», «забей», «всё равно», «изи».",
    "videos/07.mp4": "Обида/кринж: «обидно», «неприятно», «ты меня обидел», «кринж».",
    "videos/08.mp4": "Согласие/готовность: «хорошо, братишка», «окей», «сделай», «помоги».",
    "videos/09.mp4": "Кодовая фраза пробуждения: мем «Чё» (срабатывает только на код-фразу).",
    "videos/10.mp4": "Смех/угар: «смешно», «ахаха», «ржу», «прикол», «весело».",
    "videos/11.mp4": "Страх/испуг: «страшно», «испугался», «скример».",
    "videos/12.mp4": "Недовольство/«так себе»: «ну такое», «не нравится», недоволен.",
    "videos/13.mp4": "Презрение/хитрость: «жалкий», «попался», «затроллил», «хитро».",
    "videos/14.mp4": "Приятное удивление/удача: «ничего себе», «повезло», «удача».",
    "videos/15.mp4": "Злость/возмущение: «ты что творишь», «какого чёрта», «достал».",
    "videos/16.mp4": "Растерянность: «не понимаю», «запутался», «как это работает», «ничего не понятно».",
    "videos/17.mp4": "Респект/восхищение: «удивил», «респект», «мощно», «легенда».",
    "videos/18.mp4": "Азарт/старт: «давай попробуем», «погнали», «начинаем», «рискнём».",
    "videos/19.mp4": "Неверие/шок: «это сон», «не верю», «быть не может», «шок».",
    "videos/20.mp4": "Провал/поломка: «всё упало», «сломалось», «критическая ошибка», «проиграл».",
    "videos/21.mp4": "Победа/ликование: «победа», «ура», «затащил», «мы выиграли», «именно так».",
    "videos/22.mp4": "Денежная потеря: «проиграл деньги», «нет денег», «потратил всё», «убыток».",
    "videos/23.mp4": "«Не неси бред»: «что ты несёшь», «чушь», «не говори так».",
    "videos/24.mp4": "«Иди отсюда»: «уходи», «проваливай», «исчезни», «закройся».",
    "videos/25.mp4": "Приветствие: «привет», «здорово», «хай», «ку», «добрый день/вечер».",
    "videos/26.mp4": "Прощание: «пока», «до свидания», «ухожу», «выключаюсь».",
    "videos/27.mp4": "Желание спать: «хочу спать», «засыпаю», «вырубаюсь», «пора спать», «спокойной ночи».",
    "videos/28.mp4": "Паника/дедлайн: «паника», «дедлайн», «всё горит», «хочется орать».",
    "videos/29.mp4": "Самообвинение/косяк: «я накосячил», «моя ошибка», «тупанул», «забыл сохранить».",
    "videos/30.mp4": "Оскорбление/наезд на Мэлла: «ты придурочный», «в смысле ты такое говоришь».",
    "videos/31.mp4": "Прочитано / ехидный смешок: «прочитано», «чекнул», «увидел сообщение».",
    "videos/32.mp4": "Задумался / размышляет: «дай подумать», «вспоминаю», «хм», «сложный вопрос».",
    "videos/33.mp4": "Всё ready, всё good, всё beautiful: «готово», «отправил», «всё красиво», «настроил».",
    "videos/34.mp4": "Секунду, пробую — не, ничего не нашёл: «не нашёл», «пусто», «ничего нет».",
    "videos/35.mp4": "Презрение / скепсис: «что за бред», «странно», «скепсис», «презираю».",
    "videos/36.mp4": "Флекс и танцы руками: «музыка», «флекс», «танцы», «кайф», «туса».",
    "videos/37.mp4": "Ой-ой-ой, ой бля: «баг», «ошибка», «косяк», «проблема».",
    "videos/38.mp4": "Утреннее приветствие: «доброе утро», «проснулся», «потягиваюсь», «бодрое утро».",
    "videos/39.mp4": "Чё ты думал, в сказку попал? Поехали!: «поехали», «в сказку попал», «стартуем».",
}

DEFAULT_CHAT_TEXT = "Бэм-бэм-бэм! Даже не знаю, что тебе сказать — но ты явно что-то интересное ляпнул."

AGREE_VIDEO = "videos/08.mp4"   # «Хорошо, братишка!» — действие выполнено
DENY_VIDEO = "videos/05.mp4"    # «Нет» — опасная команда
WAKE_VIDEO = "videos/09.mp4"    # «Чё» — кодовая фраза
FALLBACK_VIDEO = "videos/01.mp4"


def truncate_status(text, limit=160):
    """Короткий статус для баббла: одна строка, не длиннее limit символов."""
    s = " ".join(str(text or "").split())
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s


class AudioEngine:
    """Декодирует MP3 в WAV-кэш и проигрывает штатным плеером ОС.

    Linux — paplay (запасные: pw-play / aplay / ffplay), Windows — winsound,
    macOS — afplay. Внешний плеер не конфликтует с захватом микрофона.
    """

    def __init__(self):
        self._pcm_cache = {}
        self._wav_cache = {}
        self._lock = threading.Lock()
        self._proc = None
        self.volume = 100.0
        self._cache_dir = os.path.join(tempfile.gettempdir(), "mellper_audio_cache")
        os.makedirs(self._cache_dir, exist_ok=True)
        try:
            import soundfile as sf
            self._sf = sf
        except Exception:
            self._sf = None

    def _decode(self, path):
        """Возвращает (int16 PCM [N, channels], sample_rate)."""
        if self._sf is not None:
            data, sr = self._sf.read(path, dtype="int16", always_2d=True)
            data = np.ascontiguousarray(data, dtype=np.int16)
            if data.shape[1] == 1:
                data = np.repeat(data, 2, axis=1)
            return data, int(sr)

        # Один раз декодируем MP3 в int16 PCM через ffmpeg.
        cmd = [
            "ffmpeg", "-v", "error", "-i", path,
            "-f", "s16le", "-ac", "2", "-ar", "44100", "-"
        ]
        raw = subprocess.check_output(cmd)
        data = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).copy()
        return data, 44100

    def _get_pcm(self, path):
        with self._lock:
            if path in self._pcm_cache:
                return self._pcm_cache[path]
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        data, sr = self._decode(path)
        with self._lock:
            self._pcm_cache[path] = (data, sr)
            return data, sr

    def _wav_path(self, path, max_duration=None):
        stat = os.stat(path)
        key = (path, max_duration)
        with self._lock:
            if key in self._wav_cache:
                return self._wav_cache[key]

        data, sr = self._get_pcm(path)
        if max_duration is not None:
            frame_limit = max(1, int(max_duration * sr))
            data = data[:frame_limit]

        dur_tag = f"cut{int(max_duration * 1000)}ms" if max_duration else "full"
        wav_name = f"{os.path.splitext(os.path.basename(path))[0]}_{stat.st_mtime_ns}_{dur_tag}.wav"
        wav_path = os.path.join(self._cache_dir, wav_name)
        if not os.path.exists(wav_path):
            tmp_path = wav_path + f".{threading.get_ident()}.tmp"
            with wave.open(tmp_path, "wb") as wf:
                wf.setnchannels(data.shape[1])
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(data.tobytes())
            os.replace(tmp_path, wav_path)

        with self._lock:
            self._wav_cache[key] = wav_path
        return wav_path

    def load(self, path):
        return self._get_pcm(path)

    def preload(self, paths):
        for path in paths:
            try:
                self._get_pcm(path)
            except Exception as e:
                print(f"Не удалось предзагрузить аудио {path}: {e}")
            # Заранее готовим WAV для обычного проигрывания и для чата (2.5 с).
            try:
                self._wav_path(path)
                self._wav_path(path, 2.5)
            except Exception as e:
                print(f"Не удалось подготовить WAV {path}: {e}")

    def stop(self):
        if sys.platform == "win32":
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass
        proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=0.3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._proc = None

    def set_volume(self, percent):
        """Громкость голоса Мэлла в процентах (0–100)."""
        try:
            self.volume = max(0.0, min(100.0, float(percent)))
        except (TypeError, ValueError):
            self.volume = 100.0

    def _player_command(self, wav_path):
        """Команда системного проигрывателя WAV для текущей ОС."""
        vol = max(0.0, min(100.0, float(getattr(self, "volume", 100.0))))
        if sys.platform == "darwin":
            return ["afplay", "-v", f"{vol / 100.0:.2f}", wav_path]
        paplay = shutil.which("paplay")
        if paplay:
            # paplay: --volume принимает 0..65536 (линейно), 100% = 65536.
            return [paplay, f"--volume={int(round(vol / 100.0 * 65536))}", wav_path]
        pw_play = shutil.which("pw-play")
        if pw_play:
            return [pw_play, f"--volume={vol / 100.0:.2f}", wav_path]
        aplay = shutil.which("aplay")
        if aplay:
            return [aplay, wav_path]
        ffplay = shutil.which("ffplay")
        if ffplay:
            return [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet",
                    "-volume", str(int(round(vol))), wav_path]
        return ["paplay", wav_path]

    def play(self, path, max_duration=None):
        wav_path = self._wav_path(path, max_duration)
        self.stop()
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(
                wav_path,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
            return
        self._proc = subprocess.Popen(
            self._player_command(wav_path),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def _audio_path_for(video_path):
    return video_path.rsplit(".", 1)[0] + ".mp3"


def build_meme_catalog(memes):
    """Краткий точный словарь всех видео из memes.json: videos/XX.mp4: смысл эмоции."""
    files = set(MEME_DESCRIPTIONS.keys())
    for key in ("wake_video", "fallback_video", "idle_loop_video"):
        if memes.get(key):
            files.add(memes[key])
    files.update(memes.get("idle_random_videos", []))
    files.update(item.get("file") for item in memes.get("reactions", []) if item.get("file"))

    lines = []
    for file in sorted(files):
        desc = MEME_DESCRIPTIONS.get(file, "Мем-реакция Мэлла.")
        lines.append(f"- {file}: {desc}")
    return "\n".join(lines)


def strip_thinking(text):
    """Убирает reasoning-блоки моделей вроде Qwen3 из ответа."""
    text = str(text or "")
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # Незакрытый блок (ответ обрезан) — просто отбрасываем его.
    text = re.sub(r"<think>.*$", "", text, flags=re.DOTALL | re.IGNORECASE)
    return text.strip()


def extract_json_object(raw_text):
    """Достаёт JSON-объект из ответа LLM, даже если он обёрнут в ```json ... ``` или текст."""
    text = strip_thinking(raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            data, _ = decoder.raw_decode(text[i:])
            if isinstance(data, dict):
                return data
        except Exception:
            continue
    return None



# ============================================================================
# Этап 2: интеграции, отложенные сообщения Telegram, Steam и OCR-навигатор
# ============================================================================

# Глобальный реестр «живых» объектов (сигналы Qt, Telegram-сервис, оверлей).
_RUNTIME = {}

CHARACTER_PRESETS = [
    ("derzky", "Дерзкий Мэлл", "Дерзкий, саркастичный и самоуверенный голосовой ИИ-агент."),
    ("kind", "Добрый бро", "Тёплый, заботливый и дружелюбный бро, всегда поддерживает и помогает."),
    ("strict", "Строгий ассистент", "Строгий, лаконичный и деловой ассистент: чётко по делу, без лишних шуток."),
]


def get_character_preset(config):
    raw = str((config or {}).get("character_preset") or "derzky").strip().lower()
    valid = {key for key, _label, _desc in CHARACTER_PRESETS}
    return raw if raw in valid else "derzky"


def autostart_command():
    """Команда запуска Mellper для системного автозапуска."""
    if getattr(sys, "frozen", False):
        return [os.path.abspath(sys.executable)]
    script = os.path.abspath(__file__) if "__file__" in globals() else os.path.abspath(sys.argv[0])
    return [os.path.abspath(sys.executable), script]


def apply_autostart(enabled):
    """Включает/выключает автозапуск Mellper вместе с системой.

    Linux — ~/.config/autostart/mellper.desktop, Windows — HKCU\\...\\Run,
    macOS — ~/Library/LaunchAgents/com.mellper.agent.plist.
    """
    enabled = bool(enabled)
    cmd = autostart_command()
    try:
        if sys.platform == "win32":
            import winreg
            run_key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE,
            )
            try:
                if enabled:
                    winreg.SetValueEx(run_key, "Mellper", 0, winreg.REG_SZ, subprocess.list2cmdline(cmd))
                else:
                    try:
                        winreg.DeleteValue(run_key, "Mellper")
                    except FileNotFoundError:
                        pass
            finally:
                winreg.CloseKey(run_key)
            return True, "Автозапуск Windows обновлён."

        if sys.platform == "darwin":
            agents = os.path.expanduser("~/Library/LaunchAgents")
            plist_path = os.path.join(agents, "com.mellper.agent.plist")
            if enabled:
                os.makedirs(agents, exist_ok=True)
                from xml.sax.saxutils import escape as _xml_escape
                args_xml = "".join(f"<string>{_xml_escape(a)}</string>" for a in cmd)
                plist = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0"><dict>\n'
                    '<key>Label</key><string>com.mellper.agent</string>\n'
                    f'<key>ProgramArguments</key><array>{args_xml}</array>\n'
                    '<key>RunAtLoad</key><true/>\n'
                    '</dict></plist>\n'
                )
                with open(plist_path, "w", encoding="utf-8") as f:
                    f.write(plist)
            elif os.path.isfile(plist_path):
                os.remove(plist_path)
            return True, "Автозапуск macOS обновлён."

        autostart_dir = os.path.expanduser("~/.config/autostart")
        desktop_path = os.path.join(autostart_dir, "mellper.desktop")
        if enabled:
            os.makedirs(autostart_dir, exist_ok=True)
            exec_line = shlex.join([str(x) for x in cmd])
            content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Mellper\n"
                "Comment=Десктоп-маскот Мэлл\n"
                f"Exec={exec_line}\n"
                "Terminal=false\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            with open(desktop_path, "w", encoding="utf-8") as f:
                f.write(content)
        elif os.path.isfile(desktop_path):
            os.remove(desktop_path)
        return True, "Автозапуск добавлен в ~/.config/autostart." if enabled else "Автозапуск отключён."
    except Exception as e:
        return False, f"Не удалось изменить автозапуск: {e}"


# --------------------------- Навык 1: Telegram ------------------------------

def _normalize_contact_key(name):
    s = str(name or "").strip().lower().replace("ё", "е")
    s = re.sub(r"\s+", " ", s)
    return s


def parse_send_time(send_time, now=None):
    """Понимает «через 5 минут», «через час», «в 18:30», «завтра в 10:00»,
    ISO-дату и unix-время. Возвращает unix timestamp или None."""
    if now is None:
        now = time.time()
    if isinstance(send_time, bool) or send_time is None:
        return None
    if isinstance(send_time, (int, float)):
        ts = float(send_time)
        return ts / 1000.0 if ts > 1e12 else ts
    raw = str(send_time).strip().lower().replace("ё", "е")
    if not raw:
        return None
    raw = re.sub(r"\s+", " ", raw)

    # Числовой timestamp строкой.
    if re.fullmatch(r"\d{10}(?:\.\d+)?|\d{13}", raw):
        ts = float(raw)
        return ts / 1000.0 if ts > 1e12 else ts

    # Чистый ISO: 2026-12-27T18:30:00 / с таймзоной.
    iso_candidate = str(send_time).strip()
    try:
        dt = datetime.datetime.fromisoformat(iso_candidate.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            return dt.timestamp()
        return dt.timestamp()
    except Exception:
        pass

    # «через полчаса» / «через пол часа».
    if re.search(r"через\s+пол\s*час", raw):
        return now + 1800.0

    # «через N секунд/минут/часов/дней» (цифрами или словами).
    if "через" in raw:
        word_nums = {
            "минуту": 60, "минуты": 60, "минут": 60,
            "секунду": 1, "секунды": 1, "секунд": 1,
            "час": 3600, "часа": 3600, "часов": 3600,
            "день": 86400, "дня": 86400, "дней": 86400,
            "полминуты": 30, "полчаса": 1800,
        }
        m_word = re.search(r"через\s+(минуту|минуты|минут|секунду|секунды|секунд|час|часа|часов|день|дня|дней)", raw)
        if m_word:
            return now + float(word_nums.get(m_word.group(1), 60))
        m_num = re.search(
            r"через\s+(\d+(?:[.,]\d+)?)\s*(сек(?:унд[аы]?)?|мин(?:ут[аы]?)?|час(?:а|ов)?|ч\.?|дн(?:я|ей)?|день|дня|дней)\b",
            raw,
        )
        if m_num:
            amount = float(m_num.group(1).replace(",", "."))
            unit = m_num.group(2)
            if unit.startswith("сек"):
                mult = 1.0
            elif unit.startswith("мин"):
                mult = 60.0
            elif unit.startswith("дн") or unit == "день" or unit == "дня" or unit == "дней":
                mult = 86400.0
            else:
                mult = 3600.0
            return now + amount * mult
        # «через час-два» и прочие вариации — считаем часом.
        if "час" in raw:
            return now + 3600.0

    # «завтра в 10:00» / «сегодня в 18:30» / «в 18:30» / «18:30».
    m_time = re.search(r"(?:(сегодня|завтра)\s+)?(?:в\s+)?(\d{1,2})[:.](\d{2})", raw)
    if m_time:
        day_word, hh, mm = m_time.group(1), int(m_time.group(2)), int(m_time.group(3))
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            base = datetime.datetime.fromtimestamp(now)
            target = base.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if day_word == "завтра":
                target += datetime.timedelta(days=1)
            elif day_word is None and target.timestamp() <= now + 1:
                target += datetime.timedelta(days=1)
            return target.timestamp()

    # «27.12 18:30» / «27.12.2026 18:30».
    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%y %H:%M", "%d.%m %H:%M", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.datetime.strptime(raw, fmt)
            if "%Y" not in fmt and "%y" not in fmt:
                dt = dt.replace(year=datetime.datetime.fromtimestamp(now).year)
            return dt.timestamp()
        except Exception:
            continue

    # «в 18 часов 30 минут» / «в 18:30» уже выше.
    m_ru = re.search(r"(?:в\s+)?(\d{1,2})\s*час(?:ов|а)?(?:\s+(\d{1,2})\s*мин(?:ут[аы]?)?)?", raw)
    if m_ru:
        hh = int(m_ru.group(1))
        mm = int(m_ru.group(2) or 0)
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            target = datetime.datetime.fromtimestamp(now).replace(hour=hh, minute=mm, second=0, microsecond=0)
            if target.timestamp() <= now + 1:
                target += datetime.timedelta(days=1)
            return target.timestamp()
    return None


class TelegramService:
    """Фоновый клиент Telegram (Telethon) + планировщик отложенных сообщений.

    • schedule_message(contact, text, send_time) — ставит сообщение в таймер.
    • При событии MessageRead (собеседник прочитал отправленное сообщение)
      проигрывает videos/31.mp4 с текстом «Прочитано 😏».
    """

    READ_VIDEO = "videos/31.mp4"
    READ_TEXT = "Прочитано 😏"

    def __init__(self, config_getter, on_meme=None, on_status=None):
        self._config_getter = config_getter
        self._on_meme = on_meme
        self._on_status = on_status
        self._lock = threading.RLock()
        self._thread = None
        self._loop = None
        self._client = None
        self._stop_event = None
        self._timers = set()
        self._sent_messages = set()  # {(chat_id, message_id)}
        self._running = False
        self._ready = threading.Event()

    # ---- уведомления GUI (безопасны из любого потока) ----
    def _notify_meme(self, video, text="", duration=0.0):
        cb = self._on_meme
        if cb is None:
            print(f"[Telegram] Мем: {video} — {text}")
            return
        try:
            cb(video, text, duration)
        except Exception as e:
            print(f"[Telegram] Ошибка отправки мема в GUI: {e}")

    def _notify_status(self, text, duration_ms=3500):
        print(f"[Telegram] {text}")
        cb = self._on_status
        if cb is None:
            return
        try:
            cb(text, duration_ms)
        except Exception as e:
            print(f"[Telegram] Ошибка статуса в GUI: {e}")

    def _telegram_cfg(self):
        cfg = self._config_getter() or {}
        tg = cfg.get("telegram")
        return tg if isinstance(tg, dict) else {}

    def resolve_contact(self, contact):
        """Ищет контакт в словаре telegram.contacts (нечётко по имени).

        Возвращает (display_name, target) или (None, None).
        """
        raw = str(contact or "").strip()
        if not raw:
            return None, None
        contacts = self._telegram_cfg().get("contacts")
        if not isinstance(contacts, dict):
            contacts = {}
        norm = _normalize_contact_key(raw)
        normalized_map = {_normalize_contact_key(k): (k, v) for k, v in contacts.items()}
        if norm in normalized_map:
            key, val = normalized_map[norm]
            return str(key), str(val).strip()
        # Нечёткое совпадение (например, «сестрёнка» → «сестра»).
        matches = difflib.get_close_matches(norm, list(normalized_map.keys()), n=1, cutoff=0.65)
        if matches:
            key, val = normalized_map[matches[0]]
            return str(key), str(val).strip()
        # Прямое указание @username / id / ссылки t.me.
        if raw.startswith("@") or "t.me/" in raw or re.fullmatch(r"-?\d{5,}", raw):
            return raw, raw
        return None, None

    def is_enabled(self):
        tg = self._telegram_cfg()
        return bool(tg.get("enabled")) and bool(str(tg.get("api_id") or "").strip()) and bool(str(tg.get("api_hash") or "").strip())

    def start(self):
        """Запускает фоновый поток Telethon, если telegram.enabled == true."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._ready.clear()
            self._thread = threading.Thread(target=self._thread_main, name="MellTelegram", daemon=True)
            self._thread.start()

    def stop(self):
        with self._lock:
            self._running = False
            for t in list(self._timers):
                try:
                    t.cancel()
                except Exception:
                    pass
            self._timers.clear()
            loop = self._loop
            ev = self._stop_event
            if loop is not None and ev is not None and loop.is_running():
                try:
                    loop.call_soon_threadsafe(ev.set)
                except Exception:
                    pass
            thread = self._thread
            self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)

    def reload(self):
        self.stop()
        if self.is_enabled():
            self.start()

    def _thread_main(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._stop_event = asyncio.Event()
        try:
            self._loop.run_until_complete(self._async_main())
        except Exception as e:
            self._notify_status(f"Telegram: ошибка фонового клиента — {truncate_status(str(e), 120)}")
        finally:
            self._ready.set()
            try:
                pending = asyncio.all_tasks(self._loop)
                for task in pending:
                    task.cancel()
                if pending:
                    self._loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            except Exception:
                pass
            try:
                self._loop.close()
            except Exception:
                pass
            self._loop = None
            self._client = None
            with self._lock:
                self._running = False

    async def _async_main(self):
        tg = self._telegram_cfg()
        try:
            api_id = int(str(tg.get("api_id") or "").strip())
        except Exception:
            self._notify_status("Telegram: api_id должен быть числом.")
            self._ready.set()
            await self._stop_event.wait()
            return
        api_hash = str(tg.get("api_hash") or "").strip()
        if not api_id or not api_hash:
            self._notify_status("Telegram: не заполнены api_id/api_hash.")
            self._ready.set()
            await self._stop_event.wait()
            return
        try:
            from telethon import TelegramClient, events
            from telethon.sessions import StringSession
        except Exception as e:
            self._notify_status("Telegram: установи telethon (pip install telethon).")
            print(f"[Telegram] telethon недоступен: {e}")
            self._ready.set()
            await self._stop_event.wait()
            return

        session_string = str(tg.get("session") or "").strip()
        try:
            if session_string:
                client = TelegramClient(StringSession(session_string), api_id, api_hash)
            else:
                session_path = resolve_path(str(tg.get("session_name") or "telegram_session"))
                client = TelegramClient(session_path, api_id, api_hash)
            await client.connect()
        except Exception as e:
            self._notify_status(f"Telegram: не удалось подключиться — {truncate_status(str(e), 100)}")
            self._ready.set()
            await self._stop_event.wait()
            return

        self._client = client
        try:
            authorized = await client.is_user_authorized()
        except Exception:
            authorized = False
        if not authorized:
            self._notify_status("Telegram: сессия не авторизована. Войди в аккаунт один раз, чтобы создать session-файл.")
            self._ready.set()
            await self._stop_event.wait()
            try:
                await client.disconnect()
            except Exception:
                pass
            return

        async def _on_read(event):
            await self._handle_message_read(event)

        client.add_event_handler(_on_read, events.MessageRead)
        self._ready.set()
        self._notify_status("Telegram: фоновый клиент запущен.")
        await self._stop_event.wait()
        try:
            await client.disconnect()
        except Exception:
            pass

    async def _handle_message_read(self, event):
        chat_id = getattr(event, "chat_id", None)
        up_to = getattr(event, "up_to", None)
        event_ids = set()
        try:
            for msg in (getattr(event, "messages", None) or []):
                mid = getattr(msg, "id", None)
                if mid is not None:
                    event_ids.add(mid)
        except Exception:
            pass
        to_remove = []
        with self._lock:
            for key in list(self._sent_messages):
                cid, mid = key
                same_chat = (chat_id is None or cid == chat_id or str(cid) == str(chat_id))
                if not same_chat:
                    continue
                if event_ids:
                    hit = mid in event_ids or (up_to is not None and mid <= up_to)
                elif up_to is not None:
                    hit = mid <= up_to
                else:
                    hit = True
                if hit:
                    to_remove.append(key)
            for key in to_remove:
                self._sent_messages.discard(key)
        if to_remove:
            self._notify_meme(self.READ_VIDEO, self.READ_TEXT, 0.0)

    async def _resolve_entity(self, client, target):
        raw = str(target or "").strip()
        if "t.me/" in raw:
            raw = raw.split("t.me/", 1)[1].split("?", 1)[0].strip("/")
        target_obj = raw
        if raw.startswith("@"):
            target_obj = raw[1:]
        elif re.fullmatch(r"-?\d{5,}", raw):
            target_obj = int(raw)
        return await client.get_entity(target_obj)

    async def _send_async(self, target, text):
        client = self._client
        if client is None:
            raise RuntimeError("клиент Telegram не запущен")
        entity = await self._resolve_entity(client, target)
        sent = await client.send_message(entity, text)
        chat_id = getattr(sent, "chat_id", None)
        msg_id = getattr(sent, "id", None)
        if chat_id is not None and msg_id is not None:
            with self._lock:
                self._sent_messages.add((chat_id, msg_id))
        return sent

    def _fire(self, timer, target, text):
        with self._lock:
            self._timers.discard(timer)
        loop = self._loop
        if loop is None or not loop.is_running() or self._client is None:
            self._notify_status("Telegram: клиент не запущен — отложенное сообщение не отправлено.")
            return
        try:
            fut = asyncio.run_coroutine_threadsafe(self._send_async(target, text), loop)

            def _done(f):
                try:
                    f.result()
                    self._notify_status("Telegram: отложенное сообщение отправлено.")
                except Exception as e:
                    self._notify_status(f"Telegram: не удалось отправить — {truncate_status(str(e), 100)}")

            fut.add_done_callback(_done)
        except Exception as e:
            self._notify_status(f"Telegram: ошибка планировщика — {truncate_status(str(e), 100)}")

    def schedule_message(self, contact, text, send_time):
        """Планирует отправку сообщения. Возвращает {"ok", "message", ...}."""
        tg = self._telegram_cfg()
        if not tg.get("enabled"):
            return {"ok": False, "dangerous": False, "message": "Telegram выключен в настройках (Интеграции и навыки)."}
        text = str(text or "").strip()
        if not text:
            return {"ok": False, "dangerous": False, "message": "Текст сообщения пуст."}
        display, target = self.resolve_contact(contact)
        if not display:
            return {"ok": False, "dangerous": False, "message": f"Контакт «{contact}» не найден в словаре telegram.contacts."}
        when = parse_send_time(send_time)
        if when is None:
            return {"ok": False, "dangerous": False, "message": f"Не понял время отправки: «{send_time}»."}
        delay = max(0.0, when - time.time())
        if not self._running and self.is_enabled():
            self.start()
        holder = {}

        def _fire_wrapper():
            self._fire(holder.get("timer"), target, text)

        timer = threading.Timer(delay, _fire_wrapper)
        holder["timer"] = timer
        timer.daemon = True
        with self._lock:
            self._timers.add(timer)
        timer.start()
        when_str = datetime.datetime.fromtimestamp(when).strftime("%d.%m %H:%M")
        return {
            "ok": True,
            "dangerous": False,
            "message": f"Хорошо, братишка! Отправлю {display} в {when_str}: «{truncate_status(text, 80)}»",
            "contact": display,
            "send_at": when,
        }


def get_telegram_service(config=None):
    """Возвращает активный TelegramService (создаёт при необходимости)."""
    svc = _RUNTIME.get("telegram")
    if svc is None and config is not None:
        cfg = config
        svc = TelegramService(lambda: cfg)
        _RUNTIME["telegram"] = svc
    return svc


# --------------------------- Навык 2: Steam ---------------------------------

def _steam_find_friend(name, steam_cfg):
    friends = steam_cfg.get("friends") if isinstance(steam_cfg, dict) else None
    if not isinstance(friends, dict):
        friends = {}
    raw = str(name or "").strip()
    if not raw:
        return None, None
    norm = _normalize_contact_key(raw)
    mapped = {_normalize_contact_key(k): (k, v) for k, v in friends.items()}
    if norm in mapped:
        key, val = mapped[norm]
        return str(key), str(val).strip()
    matches = difflib.get_close_matches(norm, list(mapped.keys()), n=1, cutoff=0.65)
    if matches:
        key, val = mapped[matches[0]]
        return str(key), str(val).strip()
    # Можно передать SteamID64 или ссылку на профиль напрямую.
    if re.fullmatch(r"\d{17}", raw):
        return raw, raw
    m = re.search(r"steamcommunity\.com/(?:profiles|id)/([^/?#]+)", raw)
    if m:
        return raw, m.group(1)
    return None, None


def _launch_steam_window(steam_url):
    """Открывает окно Steam (в фоне, не блокируя запрос статуса)."""
    def _open():
        try:
            if sys.platform.startswith("linux"):
                xdg = shutil.which("xdg-open")
                if xdg:
                    subprocess.Popen([xdg, steam_url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
            webbrowser.open(steam_url)
        except Exception as e:
            print(f"[Steam] Не удалось открыть {steam_url}: {e}")

    t = threading.Thread(target=_open, daemon=True)
    t.start()


def _http_get_text(url, timeout=7.0):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
            "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _steam_game_from_web_api(steam_id, api_key):
    if not api_key or not steam_id:
        return None
    url = (
        "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
        f"?key={urllib.parse.quote(str(api_key))}&steamids={urllib.parse.quote(str(steam_id))}"
    )
    try:
        data = json.loads(_http_get_text(url, timeout=6.0))
        players = ((data.get("response") or {}).get("players") or [])
        if not players:
            return {"found": True, "in_game": False, "game": "", "state": "профиль не найден"}
        player = players[0]
        game = str(player.get("gameextrainfo") or player.get("gameid") or "").strip()
        state_map = {0: "не в сети", 1: "в сети", 2: "занят", 3: "нет на месте", 4: "спит", 5: "хочет обменяться", 6: "хочет поиграть"}
        state = state_map.get(int(player.get("personastate", 0) or 0), "в сети")
        return {"found": True, "in_game": bool(game), "game": game, "state": state}
    except Exception as e:
        print(f"[Steam] Web API недоступен: {e}")
        return None


def _steam_game_from_profile(steam_id_or_custom):
    sid = str(steam_id_or_custom or "").strip()
    if re.fullmatch(r"\d{17}", sid):
        url = f"https://steamcommunity.com/profiles/{sid}/"
    else:
        url = f"https://steamcommunity.com/id/{urllib.parse.quote(sid)}/"
    try:
        html = _http_get_text(url, timeout=7.0)
    except Exception as e:
        print(f"[Steam] Не удалось получить профиль {url}: {e}")
        return None
    # Блок текущей игры: <div class="profile_in_game_name">...</div>
    game = ""
    m = re.search(
        r'<div[^>]*class="[^"]*profile_in_game_name[^"]*"[^>]*>(.*?)</div>',
        html,
        re.IGNORECASE | re.DOTALL,
    )
    if m:
        game = re.sub(r"<[^>]+>", " ", m.group(1))
        game = " ".join(html_lib_unescape(game).split())
    in_game = bool(m)
    if not game:
        m2 = re.search(
            r'<div[^>]*class="[^"]*profile_in_game[^"]*"[^>]*>.*?<span[^>]*>(.*?)</span>',
            html,
            re.IGNORECASE | re.DOTALL,
        )
        if m2:
            game = " ".join(html_lib_unescape(re.sub(r"<[^>]+>", " ", m2.group(1))).split())
            in_game = bool(game)
    online = bool(re.search(r"profile_in_game|online", html, re.IGNORECASE))
    return {"found": True, "in_game": in_game and bool(game), "game": game, "state": "в сети" if online else "не в сети"}


def html_lib_unescape(text):
    import html as _html
    return _html.unescape(str(text or ""))


def check_steam_friend(friend_name, config=None):
    """Навык 2: открывает окно Steam и узнаёт, во что играет друг."""
    config = config or {}
    steam_cfg = config.get("steam") if isinstance(config.get("steam"), dict) else {}
    display, steam_id = _steam_find_friend(friend_name, steam_cfg)
    if not display or not steam_id:
        return {
            "ok": False,
            "dangerous": False,
            "message": f"Друг «{friend_name}» не найден в словаре steam.friends (Интеграции и навыки).",
        }
    # Визуальная демонстрация: окно друзей Steam или страница профиля.
    if re.fullmatch(r"\d{17}", str(steam_id)):
        steam_url = f"steam://url/SteamIDPage/{steam_id}"
        _launch_steam_window("steam://open/friends")
    else:
        steam_url = f"https://steamcommunity.com/id/{urllib.parse.quote(str(steam_id))}/"
        _launch_steam_window(steam_url)

    # Параллельно (в отдельном потоке) получаем статус из Web API/страницы профиля.
    api_key = str(steam_cfg.get("api_key") or "").strip()
    result_box = {}

    def _fetch():
        info = _steam_game_from_web_api(steam_id, api_key) if api_key and re.fullmatch(r"\d{17}", str(steam_id)) else None
        if not info or (not info.get("in_game") and info.get("state") == "профиль не найден"):
            info = _steam_game_from_profile(steam_id)
        result_box["info"] = info

    worker = threading.Thread(target=_fetch, daemon=True)
    worker.start()
    worker.join(timeout=9.0)
    info = result_box.get("info")
    if not info:
        return {
            "ok": True,
            "dangerous": False,
            "message": f"Открыл Steam для {display}, но статус получить не удалось (профиль закрыт или нет сети).",
            "steam_id": steam_id,
            "steam_url": steam_url,
        }
    if info.get("in_game") and info.get("game"):
        game = info["game"]
        return {
            "ok": True,
            "dangerous": False,
            "message": f"{display} сейчас играет в «{game}».",
            "game": game,
            "steam_id": steam_id,
            "steam_url": steam_url,
        }
    state = info.get("state") or "не в игре"
    return {
        "ok": True,
        "dangerous": False,
        "message": f"{display} сейчас не играет ({state}).",
        "game": "",
        "steam_id": steam_id,
        "steam_url": steam_url,
    }


# --------------------- Навык 3: экранный навигатор (OCR) --------------------

_OCR_CACHE = {"engine": None, "kind": None}
_OCR_LOCK = threading.Lock()


def _capture_screen():
    """Снимок экрана: grim на Wayland, mss на Windows/macOS/Linux, PIL-фоллбэк.

    Возвращает (BGR numpy-кадр, (left, top, width, height)) или (None, ...).
    """
    is_wayland = bool(os.environ.get("WAYLAND_DISPLAY")) or os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
    if sys.platform.startswith("linux") and is_wayland and shutil.which("grim"):
        try:
            res = subprocess.run(["grim", "-"], capture_output=True, timeout=6.0)
            if res.returncode == 0 and res.stdout:
                arr = np.frombuffer(res.stdout, dtype=np.uint8)
                img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if img is not None:
                    h, w = img.shape[:2]
                    return img, (0, 0, w, h)
        except Exception as e:
            print(f"[Экран] grim не сработал: {e}")

    try:
        import mss
        with mss.mss() as sct:
            monitors = sct.monitors or []
            mon = monitors[1] if len(monitors) > 1 else (monitors[0] if monitors else {"left": 0, "top": 0, "width": 1920, "height": 1080})
            shot = sct.grab(mon)
            img = np.array(shot)
            if img.ndim == 3 and img.shape[2] >= 3:
                # mss отдаёт BGRA — первые три канала уже в порядке BGR.
                img = np.ascontiguousarray(img[:, :, :3])
            return img, (int(mon.get("left", 0)), int(mon.get("top", 0)), int(mon.get("width", img.shape[1])), int(mon.get("height", img.shape[0])))
    except Exception as e:
        print(f"[Экран] mss недоступен: {e}")

    # Последний фоллбэк: Pillow ImageGrab (если установлен).
    try:
        from PIL import ImageGrab
        img = np.array(ImageGrab.grab())
        if img.ndim == 3:
            img = cv2.cvtColor(img[:, :, :3], cv2.COLOR_RGB2BGR)
        h, w = img.shape[:2]
        return img, (0, 0, w, h)
    except Exception as e:
        print(f"[Экран] Не удалось сделать скриншот: {e}")
        return None, (0, 0, 0, 0)


def _ocr_get_engine():
    with _OCR_LOCK:
        if _OCR_CACHE["engine"] is not None:
            return _OCR_CACHE["kind"], _OCR_CACHE["engine"]
        try:
            from rapidocr_onnxruntime import RapidOCR
            engine = RapidOCR()
            _OCR_CACHE["engine"] = engine
            _OCR_CACHE["kind"] = "rapidocr"
            return "rapidocr", engine
        except Exception as e:
            print(f"[OCR] rapidocr_onnxruntime недоступен: {e}")
        try:
            import easyocr
            engine = easyocr.Reader(["ru", "en"], gpu=False, verbose=False)
            _OCR_CACHE["engine"] = engine
            _OCR_CACHE["kind"] = "easyocr"
            return "easyocr", engine
        except Exception as e:
            print(f"[OCR] easyocr недоступен: {e}")
        return None, None


def _ocr_image(image_bgr):
    """Распознаёт текст и координаты. Возвращает список dict:
    {"text", "score", "x", "y", "w", "h", "cx", "cy"} (координаты кадра)."""
    kind, engine = _ocr_get_engine()
    if engine is None:
        return None
    items = []
    if kind == "rapidocr":
        tmp_path = None
        try:
            fd, tmp_path = tempfile.mkstemp(prefix="mell_ocr_", suffix=".png")
            os.close(fd)
            cv2.imwrite(tmp_path, image_bgr)
            result, _elapse = engine(tmp_path)
            for entry in (result or []):
                try:
                    box, text, score = entry[0], str(entry[1]), float(entry[2])
                    xs = [float(pt[0]) for pt in box]
                    ys = [float(pt[1]) for pt in box]
                    x, y = min(xs), min(ys)
                    w, h = max(xs) - x, max(ys) - y
                    if text.strip():
                        items.append({"text": text.strip(), "score": score, "x": x, "y": y, "w": w, "h": h,
                                      "cx": x + w / 2.0, "cy": y + h / 2.0})
                except Exception:
                    continue
        except Exception as e:
            print(f"[OCR] Ошибка RapidOCR: {e}")
            return None
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
        return items
    if kind == "easyocr":
        try:
            result = engine.readtext(image_bgr)
            for entry in (result or []):
                box, text, score = entry[0], str(entry[1]), float(entry[2])
                xs = [float(pt[0]) for pt in box]
                ys = [float(pt[1]) for pt in box]
                x, y = min(xs), min(ys)
                w, h = max(xs) - x, max(ys) - y
                if text.strip():
                    items.append({"text": text.strip(), "score": score, "x": x, "y": y, "w": w, "h": h,
                                  "cx": x + w / 2.0, "cy": y + h / 2.0})
        except Exception as e:
            print(f"[OCR] Ошибка EasyOCR: {e}")
            return None
        return items
    return None


_GENERIC_TARGET_WORDS = {
    "кнопка", "кнопку", "кнопки", "ссылка", "ссылку", "ссылки", "пункт", "пункте",
    "меню", "поле", "поля", "надпись", "надписи", "элемент", "иконка", "иконку",
    "найди", "нажми", "открой", "на", "в", "по", "the", "button", "link", "click",
    "find", "on", "screen", "экране", "экрана",
}


def _match_target_text(target, ocr_items):
    """Ищет наиболее подходящую OCR-строку под описание target."""
    raw = str(target or "").strip().lower().replace("ё", "е")
    if not raw:
        return None
    tokens = [t for t in re.findall(r"[\w\-]+", raw) if len(t) > 1 and t not in _GENERIC_TARGET_WORDS]
    phrase = " ".join(tokens) if tokens else raw
    best = None
    best_score = 0.0
    for item in ocr_items or []:
        text = str(item.get("text") or "").lower().replace("ё", "е").strip()
        if not text:
            continue
        score = 0.0
        if phrase and phrase == text:
            score = 1.0
        elif phrase and phrase in text:
            score = 0.95 + min(0.05, len(phrase) / max(1, len(text)) * 0.05)
        elif text in phrase and len(text) >= 3:
            score = 0.9
        else:
            if tokens:
                hits = sum(1 for tok in tokens if tok in text or text in tok)
                token_score = hits / len(tokens)
            else:
                token_score = 0.0
            seq = difflib.SequenceMatcher(None, phrase, text).ratio()
            score = max(seq * 0.85, token_score * 0.9)
            if tokens and all(tok in text for tok in tokens):
                score = max(score, 0.98)
        conf = float(item.get("score", 1.0))
        score *= (0.7 + 0.3 * max(0.0, min(1.0, conf)))
        if score > best_score:
            best_score = score
            best = item
    if best is not None and best_score >= 0.48:
        return best
    return None


def scroll_down_page(amount=5):
    """Прокручивает страницу под курсором вниз (кросс-платформенно, best effort)."""
    try:
        import pyautogui
        pyautogui.scroll(-int(amount) * 120)
        return True
    except Exception:
        pass
    try:
        from pynput.mouse import Controller as _MouseController
        _MouseController().scroll(0, -int(amount))
        return True
    except Exception:
        pass
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.mouse_event(0x0800, 0, 0, -120 * int(amount), 0)
            return True
        if sys.platform == "darwin":
            script = 'tell application "System Events" to scroll down 5'
            subprocess.run(["osascript", "-e", script], capture_output=True, timeout=3.0)
            return True
        if sys.platform.startswith("linux"):
            if shutil.which("xdotool") and os.environ.get("DISPLAY"):
                for _ in range(int(amount)):
                    subprocess.run(["xdotool", "click", "5"], capture_output=True, timeout=2.0)
                return True
            if shutil.which("ydotool"):
                for _ in range(int(amount)):
                    subprocess.run(["ydotool", "click", "5"], capture_output=True, timeout=2.0)
                return True
    except Exception as e:
        print(f"[Экран] Не удалось прокрутить: {e}")
    return False


def move_cursor_to(x, y):
    """Наводит курсор мыши на глобальные координаты (x, y) (best effort)."""
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.SetCursorPos(int(x), int(y))
            return True
        if sys.platform.startswith("linux"):
            if shutil.which("xdotool") and os.environ.get("DISPLAY"):
                subprocess.run(["xdotool", "mousemove", str(int(x)), str(int(y))], capture_output=True, timeout=2.0)
                return True
            if shutil.which("ydotool"):
                subprocess.run(["ydotool", "mousemove", "--absolute", str(int(x)), str(int(y))],
                               capture_output=True, timeout=2.0)
                return True
        if sys.platform == "darwin":
            try:
                import Quartz
                ev = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventMouseMoved, (x, y), Quartz.kCGMouseButtonLeft)
                Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
                return True
            except Exception:
                pass
    except Exception as e:
        print(f"[Экран] Не удалось переместить курсор: {e}")
    return False


def find_on_screen(target_description, config=None, highlight_callback=None):
    """Навык 3: находит текст/кнопку/ссылку на экране через OCR, при
    необходимости скроллит вниз (до 4 раз), наводит курсор и подсвечивает
    место неоновой рамкой (через Qt-оверлей)."""
    target = str(target_description or "").strip()
    if not target:
        return {"ok": False, "dangerous": False, "message": "Не указано, что искать на экране."}
    kind, engine = _ocr_get_engine()
    if engine is None:
        return {
            "ok": False,
            "dangerous": False,
            "message": "OCR не установлен: добавь rapidocr_onnxruntime или easyocr (pip install rapidocr-onnxruntime).",
        }

    last_error = ""
    for attempt in range(5):  # первичный поиск + до 4 прокруток вниз
        image, (origin_x, origin_y, _w, _h) = _capture_screen()
        if image is None:
            return {"ok": False, "dangerous": False, "message": "Не удалось сделать скриншот экрана (нужен grim на Wayland или mss)."}
        items = _ocr_image(image)
        if items is None:
            return {"ok": False, "dangerous": False, "message": "Ошибка OCR при распознавании экрана."}
        hit = _match_target_text(target, items)
        if hit is not None:
            gx = int(round(origin_x + hit["x"]))
            gy = int(round(origin_y + hit["y"]))
            gw = max(8, int(round(hit["w"])))
            gh = max(8, int(round(hit["h"])))
            center_x = gx + gw // 2
            center_y = gy + gh // 2
            move_cursor_to(center_x, center_y)
            cb = highlight_callback
            if cb is None:
                signals = _RUNTIME.get("signals")
                if signals is not None and hasattr(signals, "highlight_region"):
                    cb = signals.highlight_region.emit
            if cb is not None:
                try:
                    cb(gx, gy, gw, gh, 3000)
                except Exception as e:
                    print(f"[Экран] Ошибка подсветки: {e}")
            return {
                "ok": True,
                "dangerous": False,
                "message": f"Нашёл «{hit['text']}» на экране — навожу курсор и подсвечиваю.",
                "text": hit["text"],
                "rect": [gx, gy, gw, gh],
                "attempts": attempt + 1,
            }
        if attempt < 4:
            scrolled = scroll_down_page(5)
            if not scrolled:
                last_error = " (прокрутка недоступна на этой платформе)"
                break
            time.sleep(0.8)
    return {
        "ok": False,
        "dangerous": False,
        "message": f"Не нашёл «{target}» на экране после 4 прокруток{last_error}.",
    }


class NeonHighlightOverlay(QWidget):
    """Неоновая рамка-оверлей поверх найденного OCR-элемента (PyQt6)."""

    def __init__(self, rect, duration_ms=3000):
        super().__init__(None)
        self._rect = QRect(rect)
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        try:
            flags |= Qt.WindowType.WindowTransparentForInput
        except Exception:
            pass
        try:
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        except Exception:
            pass
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        pad = 10
        self._draw_rect = QRect(0, 0, self._rect.width() + pad * 2, self._rect.height() + pad * 2)
        self.setGeometry(self._rect.x() - pad, self._rect.y() - pad,
                         self._rect.width() + pad * 2, self._rect.height() + pad * 2)
        self._phase = 0
        self._pulse = QTimer(self)
        self._pulse.timeout.connect(self._on_pulse)
        self._pulse.start(50)
        QTimer.singleShot(int(duration_ms), self.close)

    def _on_pulse(self):
        self._phase = (self._phase + 1) % 20
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self._draw_rect.adjusted(4, 4, -4, -4)
        # Мягкое неоновое свечение: несколько полупрозрачных обводок.
        glow_layers = [
            (12, QColor(137, 180, 250, 35)),
            (8, QColor(203, 166, 247, 70)),
            (4, QColor(137, 180, 250, 130)),
            (2, QColor(245, 194, 231, 240)),
        ]
        for width, color in glow_layers:
            pen = QPen(color, width)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(rect), 10, 10)
        # Лёгкая неоновая подсветка внутри рамки.
        pulse = 18 + 8 * abs(10 - self._phase) // 10
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(137, 180, 250, pulse))
        painter.drawRoundedRect(QRectF(rect), 10, 10)
        painter.end()

    def closeEvent(self, event):
        try:
            self._pulse.stop()
        except Exception:
            pass
        super().closeEvent(event)


# ---------------- Необязательные глобальные горячие клавиши ----------------

def _parse_hotkey_for_pynput(combo):
    parts = [p.strip().lower() for p in str(combo or "").split("+") if p.strip()]
    if not parts:
        return ""
    result = []
    for part in parts:
        if len(part) == 1:
            result.append(part)
        else:
            result.append(f"<{part}>")
    return "+".join(result)


class HotkeyManager:
    """Глобальные горячие клавиши через pynput (если установлен)."""

    def __init__(self):
        self._listener = None

    def stop(self):
        listener = self._listener
        self._listener = None
        if listener is not None:
            try:
                listener.stop()
            except Exception:
                pass

    def start(self, hotkeys, actions):
        self.stop()
        try:
            from pynput import keyboard
        except Exception as e:
            print(f"[Горячие клавиши] pynput недоступен (необязательно): {e}")
            return False
        mapping = {}
        for action_name, action in (actions or {}).items():
            combo = hotkeys.get(action_name) if isinstance(hotkeys, dict) else ""
            parsed = _parse_hotkey_for_pynput(combo)
            if parsed and callable(action):
                mapping[parsed] = action
        if not mapping:
            return False
        try:
            self._listener = keyboard.GlobalHotKeys(mapping)
            self._listener.daemon = True
            self._listener.start()
            return True
        except Exception as e:
            print(f"[Горячие клавиши] Не удалось запустить: {e}")
            self._listener = None
            return False


# ============================================================================
# Универсальный LLM-клиент (OpenAI-совместимый: local / cloud / free)
# ============================================================================

DEFAULT_LOCAL_URL = "http://localhost:11434/v1"
DEFAULT_LOCAL_MODEL = "qwen3"
DEFAULT_LOCAL_TIMEOUT_SEC = 25.0
DEFAULT_CLOUD_URL = "https://api.openai.com/v1"
DEFAULT_CLOUD_MODEL = "gpt-4o-mini"
DEFAULT_FREE_URL = "https://text.pollinations.ai/openai"
DEFAULT_FREE_MODEL = "gpt-4o-mini"

LLM_MODES = [
    ("local", "Local Qwen (Ollama / локальный сервер)"),
    ("cloud", "Cloud API (OpenAI-совместимый)"),
    ("free", "Free (g4f, без ключа)"),
]
LLM_MODE_LABELS = dict(LLM_MODES)
LLM_MODE_ALIASES = {
    "local": "local", "ollama": "local", "qwen": "local", "qwen3": "local", "локальный": "local",
    "cloud": "cloud", "api": "cloud", "openai": "cloud", "облако": "cloud",
    "free": "free", "g4f": "free", "бесплатный": "free",
}


def resolve_llm_backend(config):
    """Возвращает нормализованный режим LLM: 'local' | 'cloud' | 'free'."""
    raw = str((config or {}).get("llm_mode") or "local").strip().lower()
    return LLM_MODE_ALIASES.get(raw, "local")


def _chat_completions_url(base_url):
    url = str(base_url or "").strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url
    # Pollinations: сам /openai уже является OpenAI-совместимым endpoint.
    if "text.pollinations.ai" in url and url.endswith("/openai"):
        return url
    return url + "/chat/completions"


def _http_post_json(url, payload, headers, timeout):
    try:
        import requests
    except Exception:
        requests = None

    if requests is not None:
        response = requests.post(url, json=payload, headers=headers, timeout=timeout)
        if response.status_code >= 400:
            raise RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}")
        return response.json()

    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {e.code}: {detail}") from e


def _content_to_text(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(str(part.get("text") or part.get("content") or ""))
            else:
                parts.append(str(part))
        return "".join(parts)
    return str(content)


def _is_qwen3_model(model):
    name = str(model or "").strip().lower()
    return "qwen3" in name or re.search(r"qwen[\s:_-]*3", name) is not None


def _prepare_messages_for_model(messages, model):
    """Для Qwen3 отключает режим мышления через /no_think в system-промпте."""
    messages = [dict(m) if isinstance(m, dict) else m for m in (messages or [])]
    if not _is_qwen3_model(model):
        return messages

    no_think = "/no_think"
    for msg in messages:
        if not isinstance(msg, dict) or msg.get("role") != "system":
            continue
        content = _content_to_text(msg.get("content"))
        if no_think not in content:
            content = (content.rstrip() + "\n" + no_think).strip()
        msg["content"] = content
        return messages

    messages.insert(0, {"role": "system", "content": no_think})
    return messages


def _openai_chat(url, model, api_key, messages, tools, temperature, timeout):
    messages = _prepare_messages_for_model(messages, model)
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if _is_qwen3_model(model):
        # Отключает генерацию длинных рассуждений  thinking у Qwen3.
        payload["reasoning_effort"] = "none"
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mellper/2.0",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        body = _http_post_json(url, payload, headers, timeout)
    except Exception:
        # Некоторые локальные/бесплатные серверы не поддерживают tools или
        # reasoning_effort — повторяем запрос без необязательных полей
        # (модель всё равно вернёт JSON по промпту).
        if not tools and "reasoning_effort" not in payload:
            raise
        payload.pop("tools", None)
        payload.pop("tool_choice", None)
        payload.pop("reasoning_effort", None)
        body = _http_post_json(url, payload, headers, timeout)

    if not isinstance(body, dict) or not body.get("choices"):
        raise RuntimeError(f"Некорректный ответ LLM: {str(body)[:300]}")
    message = body["choices"][0].get("message") or {}
    return {
        "content": _content_to_text(message.get("content")),
        "tool_calls": message.get("tool_calls") or [],
    }


def _g4f_chat(messages, config):
    """Бесплатный режим без ключа через g4f. Возвращает None, если g4f недоступен/упал."""
    try:
        from g4f.client import Client
    except Exception as e:
        print("g4f не установлен (pip install g4f) — пробую резервный бесплатный endpoint:", e)
        return None

    model = str(config.get("free_model") or DEFAULT_FREE_MODEL).strip() or DEFAULT_FREE_MODEL
    try:
        client = Client()
        response = client.chat.completions.create(model=model, messages=messages)
        message = response.choices[0].message
        content = _content_to_text(getattr(message, "content", ""))
        tool_calls = getattr(message, "tool_calls", None) or []
        return {"content": content, "tool_calls": tool_calls}
    except Exception as e:
        print("g4f не смог ответить — пробую резервный бесплатный endpoint:", e)
        return None


def call_llm(messages, config, tools=None, temperature=0.7):
    """
    Единая точка входа к LLM. Возвращает dict:
        {"content": str, "tool_calls": [...]}
    Режимы:
      local — OpenAI-совместимый сервер (Ollama, llama.cpp, LM Studio): local_url + local_model;
      cloud — OpenAI-совместимый API по ключу: cloud_url + cloud_api_key + cloud_model;
      free  — g4f без ключа, а если он недоступен — бесплатный OpenAI-совместимый free_url.
    """
    config = config or {}
    mode = resolve_llm_backend(config)
    timeout = float(config.get("llm_timeout_sec") or 20)

    if mode == "local":
        url = _chat_completions_url(config.get("local_url") or DEFAULT_LOCAL_URL)
        model = str(config.get("local_model") or DEFAULT_LOCAL_MODEL).strip() or DEFAULT_LOCAL_MODEL
        api_key = str(config.get("local_api_key") or "").strip()
        timeout = float(config.get("llm_timeout_sec") or DEFAULT_LOCAL_TIMEOUT_SEC)
        try:
            return _openai_chat(url, model, api_key, messages, tools, temperature, timeout)
        except Exception as e:
            print(
                f"Ошибка запроса к локальной LLM ({url}, модель «{model}», таймаут {timeout} с): "
                f"{type(e).__name__}: {e}",
                flush=True,
            )
            print("Полный traceback:\n" + traceback.format_exc(), flush=True)
            raise

    if mode == "cloud":
        url = _chat_completions_url(config.get("cloud_url") or "")
        model = str(config.get("cloud_model") or "").strip()
        api_key = str(config.get("cloud_api_key") or os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
        if not url:
            raise RuntimeError("Не задан cloud_url (Настройки LLM в меню по правой кнопке).")
        if not model:
            raise RuntimeError("Не задана cloud_model (Настройки LLM в меню по правой кнопке).")
        return _openai_chat(url, model, api_key, messages, tools, temperature, timeout)

    # free: без ключа
    message = _g4f_chat(messages, config)
    if message is not None:
        return message
    url = _chat_completions_url(config.get("free_url") or DEFAULT_FREE_URL)
    fallback_model = str(config.get("free_fallback_model") or "openai").strip() or "openai"
    return _openai_chat(url, fallback_model, "", messages, None, temperature, timeout)


# ============================================================================
# Системные инструменты (Tool Calling): open_app, run_command, open_url
# ============================================================================

COMMAND_TIMEOUT_SEC = 30

# Опасные/деструктивные команды — выполнять запрещено (срабатывает мем «Нет»).
DANGEROUS_COMMAND_PATTERNS = [
    # sudo / повышение прав
    r"\bsudo\b", r"\bsu\b", r"\bdoas\b", r"\bpkexec\b", r"\brunuser\b",
    # удаление rm -r / -f / --recursive / --force, а также rm корня, ~ или /
    r"\brm\b(?=[^;&|\n]*\s-{1,2}[a-zA-Z-]*[rf])",
    r"\brm\b[^;&|\n]*(?:\s/(?:\s|$|\*)|\s~(?:\s|$|\*|/\*|/(?:\s|$))|\s\$HOME(?:/\*|/?(?:\s|$))|--no-preserve-root|/?\*)",
    r"\brm\s+-\S",  # любые флаги rm — на всякий случай
    # форматирование и низкоуровневая запись на диски
    r"\bmkfs(?:\.[a-z0-9]+)?\b", r"\bmke2fs\b", r"\bdd\b", r"\bwipefs\b",
    r"\bshred\b", r"\bfdisk\b", r"\bsfdisk\b", r"\bgdisk\b", r"\bcfdisk\b",
    r"\bparted\b", r"\bblkdiscard\b", r"\bmkswap\b", r"\blvm\s+(?:remove|lvremove|vgremove|pvremove)\b",
    r">\s*/dev/(?:sd|hd|vd|nvme|mmcblk|disk)", r"\bof=/dev/",
    r">\s*/(?:etc|usr|bin|sbin|boot|lib|proc|sys)/", r"\btee\s+/(?:etc|usr|bin|sbin|boot|lib)\b",
    # выключение / перезагрузка
    r"\b(?:shutdown|reboot|poweroff|halt)\b",
    r"\binit\s+[06]\b", r"\btelinit\s+[06]\b",
    r"\bsystemctl\s+(?:poweroff|reboot|halt|kexec|suspend|hibernate)\b",
    # fork bomb / исполнение кода из сети / eval
    r":\s*\(\s*\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;?\s*:",
    r"\bfork\s*bomb\b",
    r"\beval\b",
    r"\b(?:curl|wget)\b[^|;&\n]*\|\s*(?:sudo\s+)?(?:ba|z|da|k)?sh\b",
    r"\b(?:curl|wget)\b[^|;&\n]*\|\s*(?:python3?|perl|ruby|node)\b",
    r"\b(?:ba|z|da|k)?sh\s+<\(\s*(?:curl|wget)\b",
    r"\bbase64\s+(?:-d|--decode)\b[^|;&\n]*\|\s*(?:ba|z|da|k)?sh\b",
    # массовое удаление пакетов / обновление системы
    r"\b(?:apt|apt-get)\s+(?:-\S+\s+)*(?:remove|purge|autoremove|upgrade|dist-upgrade|full-upgrade)\b",
    r"\b(?:pacman|yay|paru)\s+-R\w*",
    r"\b(?:dnf|yum)\s+(?:remove|erase|autoremove|upgrade)\b",
    r"\bzypper\s+(?:rm|remove|up|dup)\b",
    r"\bsnap\s+remove\b", r"\bflatpak\s+uninstall\b",
    # системные файлы, права на корень, перемещение корня
    r"/etc/(?:passwd|shadow|gshadow|sudoers)\b",
    r"\bchmod\s+(?:-[^\s]+\s+)*(?:777|a\+rwx)\s+/(?:\s|$|\*)",
    r"\bchmod\s+-R\b[^;&|\n]*\s/(?:\s|$|\*)",
    r"\bchown\s+-R\b[^;&|\n]*\s/(?:\s|$|\*)",
    r"\bmv\s+[^;&|\n]+\s+/(?:\s|$)",
    r"\bmv\s+(?:/(?:etc|usr|bin|sbin|lib|boot|home|root|var|opt|dev|proc|sys)\b|~(?:/|\s|$)|\$HOME\b)",
    # массовое убийство процессов и перезапись shell-конфигов
    r"\bkill\s+-9\s+-1\b", r"\bkillall\b", r"\bpkill\b",
    r"\bcrontab\s+-r\b", r"\bhistory\s+-c\b",
    r">\s*~/\.(?:bashrc|zshrc|profile|bash_profile|bash_login|zprofile)\b",
    r">\s*~/\.config/fish/config\.fish\b",
    # Windows: форматирование дисков и рекурсивное удаление
    r"\bformat\s+[a-z]:", r"\bdiskpart\b",
    r"\b(?:del|erase)\b[^;&|\n]*\s/[sq]", r"\b(?:rd|rmdir)\b[^;&|\n]*\s/s",
    r"\bRemove-Item\b[^;&|\n]*-Recurse",
]
_DANGEROUS_COMMAND_RE = [re.compile(p, re.IGNORECASE) for p in DANGEROUS_COMMAND_PATTERNS]


def normalize_phrase(text):
    """Нижний регистр, ё→е, без пунктуации, одиночные пробелы."""
    s = str(text or "").lower().replace("ё", "е")
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def is_dangerous_command(cmd):
    """True, если команда выглядит деструктивной (rm -rf, mkfs, dd, sudo, ...)."""
    command = str(cmd or "")
    return any(regex.search(command) for regex in _DANGEROUS_COMMAND_RE)


def _app_def(label, candidates, aliases=(), flatpak=()):
    return {
        "label": label,
        "candidates": list(candidates),
        "aliases": list(aliases),
        "flatpak": list(flatpak),
    }


# Типовые приложения (по умолчанию берётся первый установленный из candidates).
APP_CATALOG = {
    "browser": _app_def(
        "браузер",
        ["firefox", "firefox-esr", "google-chrome", "google-chrome-stable", "chromium",
         "chromium-browser", "brave-browser", "brave", "microsoft-edge", "microsoft-edge-stable",
         "opera", "vivaldi-stable", "vivaldi", "yandex-browser", "epiphany", "midori"],
        ["браузер", "browser", "интернет", "internet", "веб", "web", "обозреватель"],
        ["org.mozilla.firefox", "com.google.Chrome", "org.chromium.Chromium", "com.brave.Browser"],
    ),
    "terminal": _app_def(
        "терминал",
        ["x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "lxterminal",
         "mate-terminal", "tilix", "terminator", "kitty", "alacritty", "wezterm", "foot",
         "kgx", "xterm"],
        ["терминал", "terminal", "консоль", "console", "командная строка", "терм"],
        ["org.gnome.Console", "org.gnome.Terminal", "com.raggesilver.BlackBox"],
    ),
    "code_editor": _app_def(
        "редактор кода",
        ["code", "codium", "vscodium", "cursor", "zed", "zeditor", "subl", "sublime_text",
         "kate", "geany", "lapce", "nvim", "emacs", "gedit", "gnome-text-editor", "micro"],
        ["редактор кода", "редактор", "ide", "среда разработки", "editor"],
        ["com.visualstudio.code", "com.vscodium.codium", "dev.zed.Zed"],
    ),
    "text_editor": _app_def(
        "текстовый редактор",
        ["gnome-text-editor", "gedit", "kate", "mousepad", "leafpad", "pluma", "featherpad", "xed"],
        ["блокнот", "текстовый редактор", "заметки", "note", "notes", "text editor"],
    ),
    "files": _app_def(
        "файловый менеджер",
        ["nautilus", "dolphin", "thunar", "nemo", "pcmanfm", "caja", "doublecmd", "spacefm"],
        ["файлы", "файловый менеджер", "проводник", "file manager", "files", "nautilus", "dolphin", "thunar"],
        ["org.gnome.Nautilus"],
    ),
    "media_player": _app_def(
        "плеер",
        ["vlc", "mpv", "celluloid", "totem", "audacious", "rhythmbox", "clementine", "elisa"],
        ["плеер", "музыка", "music", "аудио", "видео", "video", "audio", "проигрыватель"],
        ["org.videolan.VLC", "io.mpv.Mpv"],
    ),
    "calculator": _app_def(
        "калькулятор",
        ["gnome-calculator", "kcalc", "qalculate-gtk", "galculator", "mate-calc", "xcalc"],
        ["калькулятор", "calculator", "calc"],
    ),
    "settings": _app_def(
        "настройки",
        ["gnome-control-center", "systemsettings", "systemsettings5", "xfce4-settings-manager",
         "mate-control-center", "cinnamon-settings", "lxqt-config"],
        ["настройки", "параметры", "settings", "системные настройки"],
    ),
    "office": _app_def(
        "LibreOffice",
        ["libreoffice", "soffice", "onlyoffice-desktopeditors", "wps"],
        ["офис", "libreoffice", "либреофис", "офисные программы", "документы"],
        ["org.libreoffice.LibreOffice"],
    ),
}

# Конкретные программы: алиас запускает именно их, а не «первый попавшийся».
DIRECT_APPS = {
    "firefox": _app_def("Firefox", ["firefox", "firefox-esr"], ["фаерфокс", "мозила", "mozilla firefox", "mozilla"], ["org.mozilla.firefox"]),
    "chrome": _app_def("Google Chrome", ["google-chrome", "google-chrome-stable"], ["гугл хром", "google chrome", "хром", "chrome"], ["com.google.Chrome"]),
    "chromium": _app_def("Chromium", ["chromium", "chromium-browser"], ["хромиум"], ["org.chromium.Chromium"]),
    "brave": _app_def("Brave", ["brave-browser", "brave"], ["brave browser", "браве"], ["com.brave.Browser"]),
    "opera": _app_def("Opera", ["opera"], ["опера"]),
    "vivaldi": _app_def("Vivaldi", ["vivaldi-stable", "vivaldi"], ["вивальди"]),
    "yandex_browser": _app_def("Яндекс Браузер", ["yandex-browser", "yandex-browser-stable"], ["яндекс браузер", "yandex browser", "яндекс"]),
    "edge": _app_def("Microsoft Edge", ["microsoft-edge", "microsoft-edge-stable"], ["microsoft edge", "эдж"]),
    "kitty": _app_def("kitty", ["kitty"], ["китти"]),
    "alacritty": _app_def("Alacritty", ["alacritty"]),
    "code": _app_def("VS Code", ["code"], ["vs code", "vscode", "visual studio code", "вс код"], ["com.visualstudio.code"]),
    "codium": _app_def("VSCodium", ["codium", "vscodium"], ["vs codium", "vscodium"], ["com.vscodium.codium"]),
    "cursor": _app_def("Cursor", ["cursor"], ["курсор"]),
    "zed": _app_def("Zed", ["zed", "zeditor"], ["зед"], ["dev.zed.Zed"]),
    "sublime": _app_def("Sublime Text", ["subl", "sublime_text"], ["sublime text", "саблайм"]),
    "kate": _app_def("Kate", ["kate"], ["кейт"]),
    "gedit": _app_def("gedit", ["gedit"], ["гедит"]),
    "nvim": _app_def("Neovim", ["nvim"], ["neovim", "неовим"]),
    "vim": _app_def("Vim", ["vim"], ["вим"]),
    "vlc": _app_def("VLC", ["vlc"], ["влс", "videolan"], ["org.videolan.VLC"]),
    "mpv": _app_def("mpv", ["mpv"], ["мпв"], ["io.mpv.Mpv"]),
    "spotify": _app_def("Spotify", ["spotify", "spotify-launcher"], ["спотифай"], ["com.spotify.Client"]),
    "obsidian": _app_def("Obsidian", ["obsidian"], ["обсидиан"], ["md.obsidian.Obsidian"]),
    "discord": _app_def("Discord", ["discord", "Discord", "discord-canary"], ["дискорд"], ["com.discordapp.Discord"]),
    "telegram": _app_def("Telegram", ["telegram-desktop", "telegram", "Telegram"], ["телеграм", "телега", "телеграмм", "tg", "telegram desktop"], ["org.telegram.desktop"]),
    "steam": _app_def("Steam", ["steam", "steam-runtime"], ["стим"], ["com.valve.Steam"]),
}

APP_LOOKUP = {}
for _key, _definition in {**APP_CATALOG, **DIRECT_APPS}.items():
    APP_LOOKUP[normalize_phrase(_key)] = _definition
    for _alias in _definition["aliases"]:
        APP_LOOKUP[normalize_phrase(_alias)] = _definition


def _launch_detached(cmd, cwd=None):
    """Запускает процесс, отвязанный от Mellper, без окна консоли."""
    if isinstance(cmd, str):
        cmd = [cmd]
    try:
        kwargs = {
            "cwd": cwd or os.path.expanduser("~"),
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        else:
            kwargs["start_new_session"] = True
            kwargs["close_fds"] = True
        subprocess.Popen(cmd, **kwargs)
        return True
    except Exception as e:
        print(f"Не удалось запустить {cmd}: {e}")
        return False


def _flatpak_installed(app_id):
    if not shutil.which("flatpak"):
        return False
    try:
        res = subprocess.run(
            ["flatpak", "info", app_id],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return res.returncode == 0
    except Exception:
        return False


# ============================================================================
# Умный запуск установленных приложений: .desktop (Linux), .lnk (Windows),
# .app (macOS) + нечёткий поиск с поддержкой транслита.
# ============================================================================

# Транслитерация русских букв в латиницу — чтобы «опенкод» находил OpenCode,
# «обс» — OBS Studio, «телега» — Telegram и т.д.
CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def transliterate(text):
    """Русский текст → латиница (для сравнения с английскими названиями)."""
    return "".join(CYRILLIC_TO_LATIN.get(ch, ch) for ch in str(text or "").lower())


def _desktop_unescape(value):
    """Раскрывает строковые escape-последовательности Desktop Entry."""
    value = str(value or "")
    return (value.replace("\\s", " ").replace("\\n", "\n")
            .replace("\\t", "\t").replace("\\r", "\r").replace("\\\\", "\\"))


_FIELD_CODE_RE = re.compile(r"%[fFuUiIcdDkKmMvVnN]")


def _desktop_exec_to_cmd(exec_line):
    """Exec из .desktop → список аргументов без field-кодов (%u, %U, %f, ...)."""
    line = str(exec_line or "").strip()
    if not line:
        return []
    # %% — экранированный литерал процента, временно прячем.
    line = line.replace("%%", "\x00")
    try:
        tokens = shlex.split(line, posix=True)
    except ValueError:
        tokens = line.split()
    cmd = []
    for token in tokens:
        token = _FIELD_CODE_RE.sub("", token).replace("\x00", "%")
        if token:
            cmd.append(token)
    # Некоторые .desktop используют префикс `env VAR=value ...`.
    if cmd and os.path.basename(cmd[0]) == "env":
        cmd = cmd[1:]
        while cmd and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", cmd[0]):
            cmd = cmd[1:]
    return cmd


def _terminal_prefix():
    """Команда запуска приложения в терминале (для Terminal=true)."""
    candidates = (
        ["xdg-terminal-exec"],
        ["alacritty", "-e"],
        ["kitty"],
        ["foot"],
        ["wezterm", "start", "--"],
        ["kgx", "--"],
        ["gnome-terminal", "--"],
        ["konsole", "-e"],
        ["xfce4-terminal", "-x"],
        ["x-terminal-emulator", "-e"],
        ["xterm", "-e"],
    )
    for cmd in candidates:
        if shutil.which(cmd[0]):
            return cmd
    return None


def _linux_desktop_dirs():
    """Папки с .desktop-файлами (пользовательские имеют приоритет)."""
    home = os.path.expanduser("~")
    data_home = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    dirs = [
        os.path.join(data_home, "applications"),
        os.path.join(data_home, "flatpak", "exports", "share", "applications"),
        "/var/lib/flatpak/exports/share/applications",
        "/usr/share/applications",
        "/usr/local/share/applications",
    ]
    data_dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    for base in data_dirs.split(":"):
        base = base.strip()
        if base:
            dirs.append(os.path.join(base, "applications"))
    result = []
    for directory in dirs:
        if directory not in result:
            result.append(directory)
    return result


def _parse_desktop_file(path):
    """Читает .desktop и возвращает описание приложения или None."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except Exception:
        return None

    section = None
    data = {}
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if section != "Desktop Entry" or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key.strip()] = value.strip()

    if data.get("Type", "Application") != "Application":
        return None
    if data.get("Hidden", "false").lower() == "true":
        return None
    if data.get("NoDisplay", "false").lower() == "true":
        return None

    name = _desktop_unescape(data.get("Name", "")).strip()
    exec_line = data.get("Exec", "").strip()
    if not name or not exec_line:
        return None

    tryexec = data.get("TryExec", "").strip()
    if tryexec:
        if not (shutil.which(tryexec) or (os.path.isabs(tryexec) and os.access(tryexec, os.X_OK))):
            return None

    cmd = _desktop_exec_to_cmd(exec_line)
    if not cmd:
        return None

    generic = _desktop_unescape(data.get("GenericName", "")).strip()
    keywords = [name]
    if generic:
        keywords.append(generic)
    # Русские и английские локализованные имена (остальные языки не нужны
    # и только зашумляют нечёткий поиск).
    for prefix in ("Name", "GenericName"):
        for locale in ("ru", "en"):
            value = data.get(f"{prefix}[{locale}]", "")
            if value:
                decoded = _desktop_unescape(value).strip()
                if decoded and decoded not in keywords:
                    keywords.append(decoded)
    # Имя файла без .desktop (например, org.telegram.desktop) — запасной ключ.
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem and stem not in keywords:
        keywords.append(stem)

    return {
        "name": name,
        "generic": generic,
        "keywords": keywords,
        "cmd": cmd,
        "terminal": data.get("Terminal", "false").lower() == "true",
        "cwd": data.get("Path", "").strip() or None,
        "path": path,
        "source": "desktop",
    }


def _scan_linux_desktop_apps():
    """Сканирует .desktop-файлы в системных и пользовательских папках."""
    apps = []
    seen_ids = set()
    for directory in _linux_desktop_dirs():
        if not os.path.isdir(directory):
            continue
        for dirpath, _dirnames, filenames in os.walk(directory):
            for filename in sorted(filenames):
                if not filename.endswith(".desktop"):
                    continue
                full = os.path.join(dirpath, filename)
                rel = os.path.relpath(full, directory).replace(os.sep, "-")
                if rel in seen_ids:
                    continue  # пользовательский .desktop уже переопределил системный
                entry = _parse_desktop_file(full)
                if entry:
                    seen_ids.add(rel)
                    apps.append(entry)
    return apps


def _scan_windows_shortcuts():
    """Сканирует .lnk-ярлыки из меню «Пуск» (общее и пользовательское)."""
    apps = []
    roots = []
    for env_name in ("APPDATA", "PROGRAMDATA"):
        base = os.environ.get(env_name)
        if base:
            roots.append(os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs"))
    seen = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, _dirnames, filenames in os.walk(root):
            folder = os.path.basename(dirpath)
            for filename in sorted(filenames):
                if not filename.lower().endswith(".lnk"):
                    continue
                full = os.path.join(dirpath, filename)
                key = os.path.normcase(full)
                if key in seen:
                    continue
                seen.add(key)
                name = os.path.splitext(filename)[0]
                keywords = [name]
                rel_dir = os.path.relpath(dirpath, root)
                if rel_dir not in (".", "") and folder not in keywords:
                    keywords.append(folder)
                apps.append({
                    "name": name,
                    "generic": "",
                    "keywords": keywords,
                    "lnk": full,
                    "source": "lnk",
                })
    return apps


def _scan_macos_apps():
    """Сканирует .app-бандлы в /Applications и ~/Applications."""
    apps = []
    roots = ["/Applications", os.path.expanduser("~/Applications")]
    seen = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, _filenames in os.walk(root):
            depth = os.path.relpath(dirpath, root).count(os.sep)
            if depth >= 2:
                dirnames[:] = []
                continue
            for dirname in sorted(dirnames):
                if not dirname.endswith(".app"):
                    continue
                full = os.path.join(dirpath, dirname)
                if full in seen:
                    continue
                seen.add(full)
                display = dirname[:-4]
                apps.append({
                    "name": display,
                    "generic": "",
                    "keywords": [display],
                    "app_path": full,
                    "source": "macapp",
                })
            # Не заходим внутрь .app-бандлов.
            dirnames[:] = [d for d in dirnames if not d.endswith(".app")]
    return apps


def _scan_installed_apps():
    """Список установленных приложений для текущей ОС."""
    if sys.platform == "win32":
        return _scan_windows_shortcuts()
    if sys.platform == "darwin":
        return _scan_macos_apps()
    return _scan_linux_desktop_apps()


INSTALLED_APPS = []
_INSTALLED_APPS_READY = False
_INSTALLED_APPS_LOCK = threading.Lock()


def refresh_installed_apps(force=False):
    """Сканирует установленные приложения (один раз за запуск или принудительно)."""
    global INSTALLED_APPS, _INSTALLED_APPS_READY
    with _INSTALLED_APPS_LOCK:
        if _INSTALLED_APPS_READY and not force:
            return INSTALLED_APPS
        try:
            apps = _scan_installed_apps()
        except Exception as e:
            print(f"Не удалось просканировать установленные приложения: {e}")
            apps = []
        INSTALLED_APPS = apps
        _INSTALLED_APPS_READY = True
        print(f"Найдено установленных приложений: {len(apps)}")
        return apps


def _token_score(qt, kt):
    """Схожесть одного слова запроса со словом названия приложения (0..1)."""
    if not qt or not kt:
        return 0.0
    if qt == kt:
        return 1.0
    if (kt.startswith(qt) or qt.startswith(kt)) and min(len(qt), len(kt)) >= 3:
        return 0.85 + 0.13 * (min(len(qt), len(kt)) / max(len(qt), len(kt)))
    if len(qt) >= 3 and len(kt) >= 3:
        ratio = difflib.SequenceMatcher(None, qt, kt).ratio()
        if ratio >= 0.75:
            return ratio
    return 0.0


def _string_score(q, k):
    """Схожесть строк целиком (для слитных названий вроде «опенкод»/OpenCode)."""
    if not q or not k:
        return 0.0
    if q == k:
        return 1.0
    if (k.startswith(q) or q.startswith(k)) and min(len(q), len(k)) >= 3:
        return 0.85 + 0.13 * (min(len(q), len(k)) / max(len(q), len(k)))
    if len(q) < 3:
        return 0.0
    ratio = difflib.SequenceMatcher(None, q, k).ratio()
    return ratio if ratio >= 0.72 else 0.0


def _fuzzy_score(query, entry):
    """Оценка схожести запроса с приложением (0..1), с учётом транслита."""
    q = normalize_phrase(query)
    if not q:
        return 0.0
    q_lat = normalize_phrase(transliterate(q))
    best = 0.0
    for keyword in entry.get("keywords", []):
        k = normalize_phrase(keyword)
        if not k:
            continue
        k_lat = normalize_phrase(transliterate(k))
        variants = ((q, k), (q_lat, k_lat), (q_lat, k), (q, k_lat))
        for qv, kv in variants:
            if not qv or not kv:
                continue
            # 1) Сравнение названий целиком («опенкод» → «openkod» → OpenCode).
            best = max(best, _string_score(qv, kv))
            if best >= 1.0:
                return 1.0
            # 2) Пословное сравнение: запрос «обс» ↔ «OBS Studio».
            q_tokens = qv.split()
            k_tokens = kv.split()
            if len(q_tokens) == 1:
                best = max(best, max(_token_score(q_tokens[0], kt) for kt in k_tokens))
            else:
                token_scores = []
                for qt in q_tokens:
                    score = max(_token_score(qt, kt) for kt in k_tokens)
                    if score <= 0.0:
                        break
                    token_scores.append(score)
                if token_scores and len(token_scores) == len(q_tokens):
                    best = max(best, 0.95 * min(token_scores))
    return best


def _launch_installed_entry(entry):
    """Запускает найденное приложение. Возвращает (ok, error_text)."""
    source = entry.get("source")
    try:
        if source == "desktop":
            cmd = list(entry.get("cmd") or [])
            if not cmd:
                return False, "пустая команда запуска"
            if entry.get("terminal"):
                prefix = _terminal_prefix()
                if not prefix:
                    return False, "не найден эмулятор терминала"
                cmd = prefix + cmd
            if _launch_detached(cmd, cwd=entry.get("cwd")):
                return True, ""
            return False, "не удалось запустить команду"
        if source == "lnk":
            if sys.platform == "win32" and hasattr(os, "startfile"):
                os.startfile(entry["lnk"])
                return True, ""
            return False, "os.startfile недоступен"
        if source == "macapp":
            if _launch_detached(["open", entry["app_path"]]):
                return True, ""
            return False, "команда open не сработала"
        return False, "неизвестный тип приложения"
    except Exception as e:
        return False, str(e)


def open_app(name):
    """open_app(name) — запуск любого установленного приложения.

    Порядок: точный словарь алиасов → нечёткий поиск по установленным
    приложениям (.desktop / .lnk / .app, с транслитом) → команда из PATH.
    """
    raw = str(name or "").strip()
    if not raw:
        return {"ok": False, "dangerous": False, "message": "Не указано имя приложения."}

    catalog_app = APP_LOOKUP.get(normalize_phrase(raw))
    if catalog_app:
        for candidate in catalog_app["candidates"]:
            exe = shutil.which(candidate)
            if exe and _launch_detached([exe]):
                return {"ok": True, "dangerous": False, "message": f"Запускаю {catalog_app['label']}."}
        for app_id in catalog_app["flatpak"]:
            if _flatpak_installed(app_id) and _launch_detached(["flatpak", "run", app_id]):
                return {"ok": True, "dangerous": False, "message": f"Запускаю {catalog_app['label']} (flatpak)."}

    # Нечёткий поиск среди установленных приложений (включая русские названия
    # и транслит: «опенкод» → OpenCode, «обс» → OBS Studio, «телега» → Telegram).
    installed = refresh_installed_apps()
    if installed:
        if catalog_app:
            queries = [catalog_app["label"], *catalog_app["aliases"], *catalog_app["candidates"]]
        else:
            queries = [raw, transliterate(raw)]
        best_entry = None
        best_score = 0.0
        for entry in installed:
            score = max(_fuzzy_score(q, entry) for q in queries)
            if score > best_score:
                best_entry, best_score = entry, score
        norm_raw = normalize_phrase(raw)
        threshold = 0.72
        if not catalog_app and len(norm_raw) <= 2:
            threshold = 0.9
        if best_entry is not None and best_score >= threshold:
            ok, err = _launch_installed_entry(best_entry)
            if ok:
                return {
                    "ok": True,
                    "dangerous": False,
                    "message": f"Запускаю {best_entry['name']}.",
                }
            print(f"Не удалось запустить {best_entry.get('name')}: {err}")

    if catalog_app:
        return {"ok": False, "dangerous": False, "message": f"Не нашёл «{catalog_app['label']}» в системе."}

    # Неизвестное имя: пробуем как готовую команду (без аргументов и shell-символов).
    if re.fullmatch(r"[A-Za-z0-9_.+-]+", raw):
        exe = shutil.which(raw)
        if exe and _launch_detached([exe]):
            return {"ok": True, "dangerous": False, "message": f"Запускаю {raw}."}
    return {"ok": False, "dangerous": False, "message": f"Не знаю такое приложение: «{raw}»."}


def _shell_command(command):
    """Команда для системного shell (bash/sh на Unix, cmd.exe на Windows)."""
    if sys.platform == "win32":
        return [os.environ.get("COMSPEC", "cmd.exe"), "/c", command]
    shell = shutil.which("bash") or "/bin/sh"
    return [shell, "-c", command]


def run_command(cmd, timeout=None, cwd=None):
    """run_command(cmd) — безопасная команда с таймаутом; деструктивные запрещены."""
    command = str(cmd or "").strip()
    if not command:
        return {"ok": False, "dangerous": False, "message": "Пустая команда."}
    if is_dangerous_command(command):
        return {"ok": False, "dangerous": True, "message": "Запрещённая деструктивная команда — не буду выполнять."}
    if len(command) > 1000:
        return {"ok": False, "dangerous": False, "message": "Команда слишком длинная."}

    timeout = float(timeout or COMMAND_TIMEOUT_SEC)
    workdir = cwd or os.path.expanduser("~")
    popen_kwargs = {
        "cwd": workdir,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
    }
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        popen_kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(_shell_command(command), **popen_kwargs)
    except Exception as e:
        return {"ok": False, "dangerous": False, "message": f"Не смог запустить команду: {e}"}

    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            if sys.platform != "win32":
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.communicate(timeout=1)
        except Exception:
            pass
        return {"ok": False, "dangerous": False, "message": f"Команда не уложилась в {int(timeout)} сек."}

    ok = proc.returncode == 0
    output = " ".join(((out or "").strip() or (err or "").strip()).split())
    if not output:
        output = "Готово." if ok else f"Ошибка (код {proc.returncode})."
    if not ok and (err or "").strip() and (out or "").strip():
        output = " ".join((err or "").strip().split())
    return {"ok": ok, "dangerous": False, "message": output[:400]}


def _looks_like_url(value):
    v = str(value or "").strip()
    if re.match(r"^https?://", v, re.IGNORECASE):
        return v
    if v.startswith("//"):
        return "https:" + v
    if re.match(r"^(?:localhost|127\.0\.0\.1|0\.0\.0\.0)(?::\d+)?(?:/\S*)?$", v, re.IGNORECASE):
        return "http://" + v
    if re.match(
        r"^(?:www\.)?[\w-]+(?:\.[\w-]+)*\.[A-Za-z\u0400-\u04FF]{2,}(?::\d+)?(?:[/?#]\S*)?$",
        v, flags=re.UNICODE,
    ):
        return "https://" + v
    return ""


def open_url(query_or_url, config=None):
    """open_url(query_or_url) — открыть сайт или поиск в браузере по умолчанию.

    Linux: xdg-open (с запасным webbrowser), Windows/macOS: webbrowser.open().
    """
    value = str(query_or_url or "").strip()
    if not value:
        return {"ok": False, "dangerous": False, "message": "Не указано, что открыть."}

    url = _looks_like_url(value)
    if not url:
        template = str((config or {}).get("search_url") or "https://www.google.com/search?q={query}")
        if "{query}" in template:
            url = template.replace("{query}", urllib.parse.quote_plus(value))
        else:
            url = template.rstrip("/") + urllib.parse.quote_plus(value)

    if sys.platform.startswith("linux"):
        xdg = shutil.which("xdg-open")
        if xdg and _launch_detached([xdg, url]):
            return {"ok": True, "dangerous": False, "message": f"Открываю: {value}", "url": url}
    try:
        opened = webbrowser.open(url, new=2)
        if opened is False:
            return {"ok": False, "dangerous": False, "message": "Не нашёл браузер по умолчанию.", "url": url}
        return {"ok": True, "dangerous": False, "message": f"Открываю: {value}", "url": url}
    except Exception as e:
        return {"ok": False, "dangerous": False, "message": f"Не смог открыть ссылку: {e}"}


TOOL_ALIASES = {
    "open_app": ["open_app", "open_application", "launch_app", "start_app", "run_app", "app", "open_program", "launch_program"],
    "run_command": ["run_command", "execute_command", "run_bash", "run_shell", "bash", "shell", "command", "execute", "terminal_command", "run_terminal"],
    "open_url": ["open_url", "open_browser", "browser", "search", "search_web", "visit_url", "open_site", "open_link", "google"],
    "schedule_telegram_message": [
        "schedule_telegram_message", "schedule_telegram", "schedule_tg_message",
        "telegram_schedule", "send_telegram_later", "delayed_telegram_message",
        "telegram_message", "send_telegram_message", "отложенное_сообщение",
    ],
    "check_steam_friend": [
        "check_steam_friend", "steam_friend", "steam_friend_status", "check_steam",
        "steam_status", "friend_steam_status", "проверить_друга_steam",
    ],
    "find_on_screen": [
        "find_on_screen", "screen_finder", "find_screen", "find_on_desktop",
        "screen_navigator", "ocr_find", "find_text_on_screen", "найти_на_экране",
    ],
}


def normalize_tool_name(name):
    key = str(name or "").strip().lower()
    key = re.sub(r"[\s\-]+", "_", key).strip("_")
    for canonical, aliases in TOOL_ALIASES.items():
        if key == canonical or key in aliases:
            return canonical
    return ""


def normalize_tool_args(tool, args):
    if not isinstance(args, dict):
        args = {}

    def pick(*keys):
        for k in keys:
            val = args.get(k)
            if val not in (None, ""):
                return val
        return ""

    if tool == "open_app":
        return {"name": str(pick("name", "app", "application", "app_name", "program", "value", "text")).strip()}
    if tool == "run_command":
        cmd = pick("cmd", "command", "args", "args_string", "script", "bash", "text")
        if isinstance(cmd, list):
            cmd = " ".join(str(x) for x in cmd)
        return {"cmd": str(cmd).strip()}
    if tool == "open_url":
        value = pick("query_or_url", "query", "url", "q", "search", "site", "link", "value", "text", "name")
        return {"query_or_url": str(value).strip()}
    if tool == "schedule_telegram_message":
        contact = pick("contact", "name", "to", "recipient", "user", "кому", "контакт")
        text = pick("text", "message", "msg", "content", "body", "сообщение", "текст")
        send_time = pick("send_time", "time", "when", "at", "datetime", "date", "время", "когда")
        return {
            "contact": str(contact).strip(),
            "text": str(text).strip(),
            "send_time": str(send_time).strip(),
        }
    if tool == "check_steam_friend":
        friend = pick("friend_name", "friend", "name", "steam_friend", "user", "друг", "ник")
        return {"friend_name": str(friend).strip()}
    if tool == "find_on_screen":
        target = pick("target_description", "target", "description", "query", "text", "element", "label", "что_найти", "цель")
        return {"target_description": str(target).strip()}
    return {}


def execute_tool(tool_name, args=None, config=None):
    """Выполняет инструмент и возвращает {"ok", "dangerous", "message", ...}."""
    tool = normalize_tool_name(tool_name)
    if not tool:
        return {"ok": False, "dangerous": False, "message": f"Неизвестный инструмент: {tool_name}"}
    norm_args = normalize_tool_args(tool, args if isinstance(args, dict) else {})
    try:
        if tool == "run_command":
            cmd = norm_args["cmd"]
            if bool((config or {}).get("safe_mode", False)):
                # Безопасный режим: shell-команды запрещены полностью.
                result = {
                    "ok": False,
                    "dangerous": True,
                    "message": "Безопасный режим включён — shell-команды запрещены (отключи safe_mode в настройках).",
                }
            elif is_dangerous_command(cmd):
                result = {"ok": False, "dangerous": True, "message": "Запрещённая деструктивная команда — не буду выполнять."}
            else:
                result = run_command(cmd, timeout=(config or {}).get("command_timeout_sec"))
        elif tool == "open_app":
            result = open_app(norm_args["name"])
        elif tool == "schedule_telegram_message":
            service = get_telegram_service(config)
            if service is None:
                result = {"ok": False, "message": "Telegram-сервис не инициализирован."}
            else:
                result = service.schedule_message(
                    norm_args["contact"], norm_args["text"], norm_args["send_time"]
                )
        elif tool == "check_steam_friend":
            result = check_steam_friend(norm_args["friend_name"], config=config)
        elif tool == "find_on_screen":
            result = find_on_screen(norm_args["target_description"], config=config)
        else:
            result = open_url(norm_args["query_or_url"], config=config)
    except Exception as e:
        result = {"ok": False, "dangerous": False, "message": f"Ошибка инструмента: {e}"}
    result.setdefault("dangerous", False)
    return result


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Запустить любое установленное приложение (.desktop в Linux, ярлык из меню Пуск в Windows, .app в macOS): браузер, терминал, steam, telegram, discord, obs studio, opencode, редактор кода, файловый менеджер, плеер и т.д. Понимает русские названия и транслит.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "Название приложения, например: браузер, терминал, steam, telegram, vs code, опенкод, обс, телега"}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Выполнить безопасную bash-команду: создать файл/папку, узнать погоду (curl wttr.in) или IP, громкость (wpctl), плеер (playerctl). Деструктивные команды (rm -rf, mkfs, dd, sudo) запрещены.",
            "parameters": {
                "type": "object",
                "properties": {"cmd": {"type": "string", "description": "Команда bash, например: wpctl set-volume @DEFAULT_AUDIO_SINK@ 10%+"}},
                "required": ["cmd"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_url",
            "description": "Открыть сайт по URL или выполнить поисковый запрос в браузере по умолчанию.",
            "parameters": {
                "type": "object",
                "properties": {"query_or_url": {"type": "string", "description": "URL (youtube.com) или поисковый запрос (погода в Москве)"}},
                "required": ["query_or_url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "schedule_telegram_message",
            "description": "Отложенное сообщение в Telegram: отправить text указанному contact из словаря telegram.contacts в send_time (например «через 5 минут», «через час», «в 18:30», «завтра в 10:00»). Мэлл сразу отвечает мемом 08.mp4 «Хорошо, братишка!», а когда собеседник прочитает сообщение — мемом 31.mp4 «Прочитано 😏».",
            "parameters": {
                "type": "object",
                "properties": {
                    "contact": {"type": "string", "description": "Имя контакта из словаря telegram.contacts, например «сестра»"},
                    "text": {"type": "string", "description": "Текст сообщения"},
                    "send_time": {"type": "string", "description": "Когда отправить: «через 5 минут», «через час», «в 18:30», «завтра в 09:00»"},
                },
                "required": ["contact", "text", "send_time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_steam_friend",
            "description": "Проверить, во что играет друг в Steam: открывает окно друзей/профиль Steam и узнаёт статус игры через Steam Web API или публичную страницу профиля, затем отвечает в баббле.",
            "parameters": {
                "type": "object",
                "properties": {
                    "friend_name": {"type": "string", "description": "Имя друга из словаря steam.friends (например «ishachok») или SteamID64"},
                },
                "required": ["friend_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_on_screen",
            "description": "Экранный навигатор: делает скриншот, распознаёт текст/кнопки/ссылки через OCR, при необходимости прокручивает страницу вниз до 4 раз, наводит курсор мыши на элемент и на 3 секунды подсвечивает его неоновой рамкой.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_description": {"type": "string", "description": "Что найти на экране, например «кнопка Войти» или «настройки»"},
                },
                "required": ["target_description"],
            },
        },
    },
]

# ============================================================================
# Триггеры мемов, промпт агента и разбор структурированного ответа LLM
# ============================================================================

def find_wake_phrase(text, config, memes):
    """Точное совпадение кодовой фразы активации → videos/09.mp4, иначе None."""
    norm_text = normalize_phrase(text)
    if not norm_text:
        return None
    phrases = []
    if config.get("wake_phrase"):
        phrases.append(config.get("wake_phrase"))
    wake_phrases = config.get("wake_phrases")
    if isinstance(wake_phrases, (list, tuple)):
        phrases.extend(wake_phrases)
    elif wake_phrases:
        phrases.append(wake_phrases)
    if any(norm_text == normalize_phrase(phrase) for phrase in phrases if normalize_phrase(phrase)):
        return memes.get("wake_video", WAKE_VIDEO)
    return None


def _valid_meme_files(memes):
    valid_files = set(MEME_DESCRIPTIONS.keys())
    for key in ("wake_video", "fallback_video", "idle_loop_video"):
        if memes.get(key):
            valid_files.add(memes[key])
    valid_files.update(memes.get("idle_random_videos", []))
    valid_files.update(item.get("file") for item in memes.get("reactions", []) if item.get("file"))
    return valid_files


def build_agent_system_prompt(memes, config=None):
    catalog = build_meme_catalog(memes)
    fallback_file = memes.get("fallback_video") or FALLBACK_VIDEO
    preset = get_character_preset(config)
    if preset == "kind":
        persona = (
            "Ты — Мэлл, добрый, тёплый и заботливый голосовой ИИ-агент по прозвищу «Добрый бро», "
            "который живёт на рабочем столе компьютера. Ты всегда поддерживаешь пользователя, говоришь по-доброму, "
            "с лёгким юмором и заботой."
        )
        style_hint = "добрым, дружелюбным и заботливым ответом в стиле Мэлла"
    elif preset == "strict":
        persona = (
            "Ты — Мэлл, строгий, лаконичный и деловой голосовой ИИ-агент-ассистент, "
            "который живёт на рабочем столе компьютера. Говоришь чётко, по делу, без лишних шуток и воды."
        )
        style_hint = "строгим, лаконичным и деловым ответом ассистента"
    else:
        persona = (
            "Ты — Мэлл, дерзкий, саркастичный и самоуверенный голосовой ИИ-агент, который живёт на рабочем столе компьютера."
        )
        style_hint = "дерзким, живым, саркастичным ответом в стиле Мэлла"
    return (
        persona + " "
        "Тебе дают распознанную голосовую фразу пользователя (возможны ошибки распознавания). "
        "Ты реально управляешь компьютером через инструменты (Tool Calling) и одновременно реагируешь мемами.\n\n"

        "ИНСТРУМЕНТЫ:\n"
        "1. open_app(name) — запустить ЛЮБОЕ установленное приложение по имени: браузер, терминал, steam, telegram, discord, obsidian, "
        "редактор кода (vs code, cursor, zed, opencode), obs studio, файловый менеджер, плеер, калькулятор, настройки и т.д. "
        "Можно называть приложение по-русски или транслитом («опенкод», «обс», «телега», «хром», «стим») — поиск нечёткий.\n"
        "2. run_command(cmd) — выполнить безопасную команду в домашней папке. Примеры: "
        "\"mkdir -p ~/Projects/new_folder\", \"touch ~/note.txt\", \"curl -s 'wttr.in/Moscow?format=3'\" (погода), "
        "\"curl -s ifconfig.me\" (IP), \"wpctl set-volume @DEFAULT_AUDIO_SINK@ 10%+\" / \"wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle\" (громкость), "
        "\"playerctl play-pause\" / \"playerctl next\" (плеер), \"df -h\" (диск). "
        "ЗАПРЕЩЕНЫ деструктивные команды: rm -rf, rm -f, mkfs, dd, sudo, su, chmod/chown -R на /, shutdown/reboot, "
        "форматирование дисков, удаление пакетов, curl|sh и т.п. Если пользователь просит такое — НЕ вызывай инструмент, "
        "верни action \"chat\" с дерзким отказом.\n"
        "3. open_url(query_or_url) — открыть сайт или поиск в браузере по умолчанию. "
        "Если это URL/домен — откроется сайт, иначе — поиск по запросу.\n"
        "4. schedule_telegram_message(contact, text, send_time) — НАВЫК 1: отложенное сообщение в Telegram. "
        "contact — имя из словаря telegram.contacts (например «сестра»), text — текст, send_time — «через 5 минут», "
        "«через час», «в 18:30», «завтра в 10:00». Мэлл сразу отвечает мемом 08.mp4 «Хорошо, братишка!», "
        "отправляет сообщение в назначенное время, а когда собеседник прочитает — включает 31.mp4 «Прочитано 😏».\n"
        "5. check_steam_friend(friend_name) — НАВЫК 2: проверить, во что играет друг в Steam. "
        "friend_name — имя из словаря steam.friends (например «ishachok») или SteamID64. "
        "Открывает окно друзей/профиль Steam и сообщает в баббле статус игры друга.\n"
        "6. find_on_screen(target_description) — НАВЫК 3: экранный навигатор. "
        "target_description — что найти на экране (например «кнопка Войти»). Делает скриншот, распознаёт текст через OCR, "
        "при необходимости скроллит вниз до 4 раз, наводит курсор и на 3 секунды подсвечивает место неоновой рамкой.\n\n"

        "ФОРМАТ ОТВЕТА — СТРОГО ОДИН JSON-ОБЪЕКТ без markdown, без пояснений и без текста вокруг:\n"
        '{"action":"tool","tool":"open_app","args":{"name":"steam"},"say":"Открываю Steam, братишка!"}\n'
        '{"action":"tool","tool":"run_command","args":{"cmd":"wpctl set-volume @DEFAULT_AUDIO_SINK@ 10%+"},"say":"Делаю громче!"}\n'
        '{"action":"tool","tool":"open_url","args":{"query_or_url":"погода в Москве"},"say":"Гляну погоду."}\n'
        '{"action":"tool","tool":"schedule_telegram_message","args":{"contact":"сестра","text":"Привет!","send_time":"через 10 минут"},"say":"Хорошо, братишка!"}\n'
        '{"action":"tool","tool":"check_steam_friend","args":{"friend_name":"ishachok"},"say":"Гляну, во что там играет."}\n'
        '{"action":"tool","tool":"find_on_screen","args":{"target_description":"кнопка Войти"},"say":"Ищу на экране."}\n'
        '{"action":"meme","file":"videos/XX.mp4","say":""}\n'
        '{"action":"chat","file":"' + fallback_file + '","text":"ответ в стиле Мэлла"}\n\n'

        "ЖЁСТКИЕ ПРАВИЛА ВЫБОРА action (соблюдай строго):\n"
        "1. ПО УМОЛЧАНИЮ ВСЕГДА выбирай \"action\": \"chat\" с \"file\": \"" + fallback_file + "\" и \"text\": "
        + style_hint + " именно на реплику пользователя (1–2 предложения, на русском).\n"
        "2. На ЛЮБЫЕ вопросы («как дела», «что делаешь», «как ты», «что как дела», «почему», «зачем», «что это»), "
        "рассуждения, болтовню и реплики без ярко выраженной эмоции отвечай ТОЛЬКО \"action\": \"chat\". "
        "Отвечать мемом на вопросы ЗАПРЕЩЕНО.\n"
        "3. \"action\": \"meme\" выбирай ТОЛЬКО если реплика пользователя на 100% совпадает с конкретной эмоцией "
        "из словаря ниже — это чистая эмоциональная реакция без вопроса и без просьбы. Примеры точных соответствий: "
        "явная похвала за сделанную работу / «молодец» / «работает» -> 02.mp4; приветствие -> 25.mp4; "
        "прощание -> 26.mp4; желание спать / «спокойной ночи» -> 27.mp4; смех -> 10.mp4; страх -> 11.mp4; "
        "злость/наезд -> 15.mp4; отказ «нет» -> 05.mp4; пофигизм -> 06.mp4. "
        "Если есть хоть малейшее сомнение или фраза не является чистой эмоцией — выбирай \"chat\".\n"
        "4. Просьба выполнить задачу (открыть приложение/сайт, создать файл, узнать погоду, изменить громкость, "
        "отправить отложенное сообщение в Telegram, проверить друга в Steam, найти что-то на экране) -> "
        "\"action\": \"tool\" с нужным инструментом и коротким \"say\"; после успешного выполнения Мэлл сам проиграет 08.mp4. "
        "Не возвращай для просьб action \"meme\".\n"
        "5. Никакого текста вне JSON.\n\n"
        "СЛОВАРЬ ВСЕХ 30 МЕМОВ (videos/XX.mp4: смысл эмоции):\n" + catalog
    )


def _decision_from_json(data, memes):
    valid_files = _valid_meme_files(memes)
    fallback_file = memes.get("fallback_video") or FALLBACK_VIDEO

    action = str(data.get("action") or "").strip().lower()
    file = str(data.get("file") or data.get("video") or data.get("meme") or "").strip().replace("\\", "/")
    text = str(data.get("say") or data.get("text") or data.get("reply") or data.get("message") or "").strip()
    tool_raw = data.get("tool") or data.get("name") or data.get("function") or ""

    if file and file not in valid_files:
        candidate = f"videos/{os.path.basename(file)}"
        if candidate in valid_files:
            file = candidate

    if normalize_tool_name(action):
        tool_raw = action
        action = "tool"

    if action == "tool":
        tool = normalize_tool_name(tool_raw)
        if tool:
            raw_args = None
            for key in ("args", "arguments", "parameters", "input"):
                if key in data:
                    raw_args = data.get(key)
                    break
            if raw_args is None:
                raw_args = data
            if isinstance(raw_args, str):
                raw_args = extract_json_object(raw_args) or {}
            return {
                "action": "tool",
                "tool": tool,
                "args": normalize_tool_args(tool, raw_args if isinstance(raw_args, dict) else {}),
                "text": text,
                "file": "",
            }
        # Инструмент не распознан — отвечаем как чат.
        return {"action": "chat", "file": fallback_file, "text": text or DEFAULT_CHAT_TEXT, "tool": "", "args": {}}

    if action == "meme":
        if file in valid_files and file != fallback_file:
            return {"action": "meme", "file": file, "text": text, "tool": "", "args": {}}
        return {"action": "chat", "file": fallback_file, "text": text or DEFAULT_CHAT_TEXT, "tool": "", "args": {}}

    # chat / talk / answer / неизвестное действие
    return {"action": "chat", "file": fallback_file, "text": text or DEFAULT_CHAT_TEXT, "tool": "", "args": {}}


def _decision_from_tool_calls(tool_calls, content):
    """Превращает нативный OpenAI tool_call в наш структурированный JSON-действие."""
    for call in tool_calls or []:
        function = (call or {}).get("function") or {}
        tool = normalize_tool_name(function.get("name"))
        if not tool:
            continue
        raw_args = function.get("arguments")
        if isinstance(raw_args, str):
            parsed = extract_json_object(raw_args)
            args = parsed if isinstance(parsed, dict) else {}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}
        text = strip_thinking(content or "").strip()
        if text.startswith("{") and extract_json_object(text) is not None:
            text = ""
        return {
            "action": "tool",
            "tool": tool,
            "args": normalize_tool_args(tool, args),
            "text": text,
            "file": "",
        }
    return None


def route_with_llm(text, memes, config):
    """
    Спрашивает LLM-агента, что делать с фразой пользователя.
    Возвращает структурированный dict:
      {"action":"tool","tool":"open_app","args":{"name":"steam"},"text":"say","file":""}
      {"action":"meme","file":"videos/XX.mp4","text":"","tool":"","args":{}}
      {"action":"chat","file":"videos/01.mp4","text":"дерзкий ответ","tool":"","args":{}}
    """
    fallback_file = memes.get("fallback_video") or FALLBACK_VIDEO
    messages = [
        {"role": "system", "content": build_agent_system_prompt(memes, config)},
        {"role": "user", "content": f"Фраза пользователя: «{text}»"},
    ]
    mode = resolve_llm_backend(config)
    # Нативную передачу tools используем для OpenAI-совместимых режимов;
    # free/g4f отвечает по JSON-промпту (инструменты описаны в системном промпте).
    tools = TOOL_SCHEMAS if mode in ("local", "cloud") else None

    try:
        message = call_llm(messages, config, tools=tools)
    except Exception as e:
        print("Ошибка LLM-агента:", e)
        return {
            "action": "chat",
            "file": fallback_file,
            "text": "Бэм-бэм-бэм! Мозги на связь не выходят — проверь LLM в меню по правой кнопке.",
            "tool": "",
            "args": {},
        }

    content = message.get("content") or ""
    tool_calls = message.get("tool_calls") or []

    if tool_calls:
        decision = _decision_from_tool_calls(tool_calls, content)
        if decision:
            return decision

    data = extract_json_object(content)
    if data is not None:
        return _decision_from_json(data, memes)

    # Модель проигнорировала JSON и ответила обычным текстом — используем как дерзкий ответ.
    plain = " ".join(strip_thinking(content).split())
    if plain:
        if len(plain) > 240:
            plain = plain[:237].rstrip() + "…"
        return {"action": "chat", "file": fallback_file, "text": plain, "tool": "", "args": {}}
    return {"action": "chat", "file": fallback_file, "text": DEFAULT_CHAT_TEXT, "tool": "", "args": {}}


# ============================================================================
# GUI: диалог настроек LLM и оверлей Мэлла
# ============================================================================

class SpeechBubble(QFrame):
    """Облачко реплики над Мэллом: тёмная плашка с бейджем-шапкой «✦ Mellper»."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("speechBubble")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMaximumWidth(300)
        self._opacity = 0.94
        self.setStyleSheet(BUBBLE_QSS)
        # Высота считается по ширине (перенос текста), но лишнее место
        # в окне не растягивает облачко.
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 11)
        layout.setSpacing(5)

        badge_row = QHBoxLayout()
        badge_row.setContentsMargins(0, 0, 0, 0)
        badge_row.setSpacing(0)
        self.badge = QLabel("✦ Mellper", self)
        self.badge.setObjectName("bubbleBadge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        badge_row.addWidget(self.badge)
        badge_row.addStretch(1)
        layout.addLayout(badge_row)

        self.label = QLabel("", self)
        self.label.setObjectName("bubbleText")
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # Фиксированная высота: высота считается по ширине (heightForWidth), но
        # при появлении лишнего места в окне облачко не растягивается.
        self.label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.label)

        m = self.layout().contentsMargins()
        self._natural_width = self.badge.sizeHint().width() + m.left() + m.right() + 4

    def setText(self, text):
        self.ensurePolished()
        self.label.ensurePolished()
        self.label.setText(str(text))
        # Естественная ширина = самое широкое из: бейдж и текст в одну строку.
        text_width = self.label.fontMetrics().horizontalAdvance(self.label.text()) + 4
        badge_width = self.badge.sizeHint().width()
        m = self.layout().contentsMargins()
        self._natural_width = max(badge_width, text_width) + m.left() + m.right() + 4
        self.updateGeometry()

    def text(self):
        return self.label.text()

    def set_opacity(self, opacity):
        """Прозрачность фона облачка (0.0–1.0)."""
        try:
            value = max(0.15, min(1.0, float(opacity)))
        except (TypeError, ValueError):
            value = 0.94
        self._opacity = value
        self.setStyleSheet(bubble_stylesheet(value))

    def heightForWidth(self, width):
        lay = self.layout()
        if lay is None:
            return super().heightForWidth(width)
        m = lay.contentsMargins()
        inner = max(1, width - m.left() - m.right())
        badge_h = self.badge.sizeHint().height()
        return m.top() + badge_h + lay.spacing() + self.label.heightForWidth(inner) + m.bottom()

    def sizeHint(self):
        width = min(self._natural_width, self.maximumWidth())
        return QSize(width, self.heightForWidth(width))

    def minimumSizeHint(self):
        return self.sizeHint()

    def resizeEvent(self, event):
        # QLabel с переносом текста внутри вложенного layout сам не всегда
        # пересчитывает высоту — фиксируем её по фактической ширине.
        super().resizeEvent(event)
        lay = self.layout()
        if lay is None:
            return
        m = lay.contentsMargins()
        inner = max(1, self.width() - m.left() - m.right())
        needed = self.label.heightForWidth(inner)
        if needed > 0 and self.label.height() != needed:
            self.label.setFixedHeight(needed)


def make_nav_icon(kind, color="#89b4fa", size=22):
    """Рисует векторную иконку вкладки настроек (QPainter, без внешних файлов)."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color), 1.8)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "skins":
        # Картинка/галерея: рамка, солнце и горы.
        painter.drawRoundedRect(QRectF(3.0, 4.5, 16.0, 13.0), 3.0, 3.0)
        painter.drawEllipse(QRectF(6.2, 7.4, 3.0, 3.0))
        painter.drawPolyline([QPoint(5, 15), QPoint(9, 11), QPoint(12, 14), QPoint(15, 11), QPoint(18, 15)])
    elif kind == "llm":
        # Процессор/мозг: чип с контактами.
        painter.drawRoundedRect(QRectF(6.0, 6.0, 10.0, 10.0), 2.5, 2.5)
        painter.drawRect(QRectF(9.0, 9.0, 4.0, 4.0))
        painter.drawLine(QPoint(8, 2), QPoint(8, 6))
        painter.drawLine(QPoint(13, 2), QPoint(13, 6))
        painter.drawLine(QPoint(8, 16), QPoint(8, 19))
        painter.drawLine(QPoint(13, 16), QPoint(13, 19))
        painter.drawLine(QPoint(2, 8), QPoint(6, 8))
        painter.drawLine(QPoint(2, 13), QPoint(6, 13))
        painter.drawLine(QPoint(16, 8), QPoint(19, 8))
        painter.drawLine(QPoint(16, 13), QPoint(19, 13))
    elif kind == "voice":
        # Микрофон.
        painter.drawRoundedRect(QRectF(8.5, 2.5, 5.0, 9.5), 2.5, 2.5)
        painter.drawArc(QRectF(5.5, 7.0, 11.0, 9.0), 180 * 16, 180 * 16)
        painter.drawLine(QPoint(11, 16), QPoint(11, 19))
        painter.drawLine(QPoint(8, 19), QPoint(14, 19))
    else:
        # Интеграции: шестерёнка/связь.
        painter.drawEllipse(QRectF(7.0, 7.0, 8.0, 8.0))
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            x1 = 11 + math.cos(rad) * 6.2
            y1 = 11 + math.sin(rad) * 6.2
            x2 = 11 + math.cos(rad) * 8.8
            y2 = 11 + math.sin(rad) * 8.8
            painter.drawLine(QPoint(int(round(x1)), int(round(y1))), QPoint(int(round(x2)), int(round(y2))))
    painter.end()
    return QIcon(pix)


class SkinCard(QFrame):
    """Карточка скина в галерее: превью, название и бейдж типа."""

    clicked = pyqtSignal(str)

    def __init__(self, skin_id, name, badge, preview_path, animated=False, parent=None):
        super().__init__(parent)
        self.skin_id = skin_id
        self.setObjectName("skinCard")
        self.setProperty("selected", False)
        self.setProperty("animated", bool(animated))
        self.setFixedWidth(152)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(9, 9, 9, 9)
        lay.setSpacing(5)
        preview = QLabel(self)
        preview.setObjectName("skinPreview")
        preview.setFixedSize(132, 100)
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pix = QPixmap(str(preview_path or ""))
        if not pix.isNull():
            preview.setPixmap(pix.scaled(
                QSize(128, 96),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))
        else:
            preview.setText("✦")
            preview.setStyleSheet("color:#6c7086; font-size:28px; background-color:#11111b; border-radius:10px;")
        lay.addWidget(preview)
        name_label = QLabel(str(name), self)
        name_label.setObjectName("skinName")
        name_label.setWordWrap(True)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setMinimumHeight(30)
        lay.addWidget(name_label)
        badge_label = QLabel(str(badge), self)
        badge_label.setObjectName("skinBadge")
        badge_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(badge_label)

    def set_selected(self, selected):
        self.setProperty("selected", bool(selected))
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.skin_id)
            event.accept()
            return
        super().mousePressEvent(event)


class LLMSettingsDialog(QDialog):
    """Окно настроек Mellper v1.1.0: левое меню вкладок с иконками и
    четыре страницы — Скины и вид, Интеллект (LLM), Голос и звук,
    Интеграции и навыки."""

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self._original_config = copy.deepcopy(config) if isinstance(config, dict) else {}
        self._selected_skin = str((config or {}).get("skin") or "")
        self._skin_cards = {}
        self._drag_offset = None
        self._test_timer = None
        self._test_result = None
        self._test_thread = None

        self.setWindowTitle("MELLPER — Настройки ассистента")
        self.setWindowIcon(make_tray_icon())
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setStyleSheet(SETTINGS_QSS)
        self.resize(920, 680)
        self.setMinimumSize(840, 600)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        panel = QFrame(self)
        panel.setObjectName("panel")
        outer.addWidget(panel)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 20, 24, 20)
        panel_layout.setSpacing(13)

        # ----- Шапка: прыгающий маскот, название и кнопка закрытия -----
        header = QWidget(panel)
        header.setObjectName("headerBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(13)

        mascot_pixmap = load_mascot_pixmap(52)
        header_draggable = [header]
        if mascot_pixmap.isNull():
            logo = QLabel("M", header)
            logo.setObjectName("logoBadge")
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            header_layout.addWidget(logo, 0, Qt.AlignmentFlag.AlignVCenter)
            header_draggable.append(logo)
        else:
            self.mascot_container = QWidget(header)
            self.mascot_container.setObjectName("mascotContainer")
            self.mascot_container.setFixedHeight(64)
            mascot_width = max(44, mascot_pixmap.width() + 12)
            self.mascot_container.setFixedWidth(mascot_width)
            self.mascot_label = QLabel(self.mascot_container)
            self.mascot_label.setObjectName("mascotLabel")
            self.mascot_label.setPixmap(mascot_pixmap)
            self.mascot_label.setFixedSize(mascot_pixmap.width(), mascot_pixmap.height())
            self.mascot_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            rest_x = (mascot_width - mascot_pixmap.width()) // 2
            rest_y = 64 - mascot_pixmap.height() - 3
            self.mascot_label.move(rest_x, rest_y)
            jump = min(9, rest_y)
            up = QPropertyAnimation(self.mascot_label, b"pos", self)
            up.setStartValue(QPoint(rest_x, rest_y))
            up.setEndValue(QPoint(rest_x, rest_y - jump))
            up.setDuration(260)
            up.setEasingCurve(QEasingCurve.Type.OutQuad)
            down = QPropertyAnimation(self.mascot_label, b"pos", self)
            down.setStartValue(QPoint(rest_x, rest_y - jump))
            down.setEndValue(QPoint(rest_x, rest_y))
            down.setDuration(290)
            down.setEasingCurve(QEasingCurve.Type.InQuad)
            self._mascot_anim = QSequentialAnimationGroup(self)
            self._mascot_anim.addAnimation(up)
            self._mascot_anim.addAnimation(down)
            self._mascot_anim.setLoopCount(-1)
            self._mascot_anim.start()
            header_layout.addWidget(self.mascot_container, 0, Qt.AlignmentFlag.AlignVCenter)
            header_draggable.extend([self.mascot_container, self.mascot_label])

        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(1)
        title = QLabel("MELLPER", header)
        title.setObjectName("titleLabel")
        subtitle = QLabel("Настройки ассистента · v1.1.0", header)
        subtitle.setObjectName("subtitleLabel")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header_layout.addLayout(title_box)
        header_layout.addStretch(1)

        close_btn = QPushButton("✕", header)
        close_btn.setObjectName("closeButton")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("Закрыть")
        close_btn.clicked.connect(self.reject)
        header_layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignTop)
        for widget in (*header_draggable, title, subtitle):
            widget.installEventFilter(self)
        panel_layout.addWidget(header)

        divider_top = QFrame(panel)
        divider_top.setObjectName("divider")
        panel_layout.addWidget(divider_top)

        # ----- Тело: левое меню вкладок + стек страниц -----
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(14)
        panel_layout.addLayout(body, 1)

        self.nav = QListWidget(panel)
        self.nav.setObjectName("settingsNav")
        self.nav.setFixedWidth(205)
        self.nav.setIconSize(QSize(20, 20))
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        for text, icon_name in (
            ("Скины и вид", "skins"),
            ("Интеллект (LLM)", "llm"),
            ("Голос и звук", "voice"),
            ("Интеграции и навыки", "integrations"),
        ):
            item = QListWidgetItem(make_nav_icon(icon_name), text)
            item.setSizeHint(QSize(180, 46))
            self.nav.addItem(item)
        body.addWidget(self.nav, 0)

        self.pages = QStackedWidget(panel)
        self.pages.setObjectName("settingsPages")
        body.addWidget(self.pages, 1)

        # --- вспомогательные функции страниц ---
        def make_page():
            scroll = QScrollArea(panel)
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
            content = QWidget()
            content.setObjectName("content")
            scroll.setWidget(content)
            lay = QVBoxLayout(content)
            lay.setContentsMargins(2, 2, 10, 4)
            lay.setSpacing(13)
            self.pages.addWidget(scroll)
            return content, lay

        def add_card(parent_widget, content_layout, text):
            card = QFrame(parent_widget)
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(17, 14, 17, 16)
            card_layout.setSpacing(10)
            head = QHBoxLayout()
            head.setContentsMargins(0, 0, 0, 0)
            head.setSpacing(7)
            dot = QLabel("✦", card)
            dot.setObjectName("cardDot")
            label = QLabel(text, card)
            label.setObjectName("sectionLabel")
            head.addWidget(dot)
            head.addWidget(label)
            head.addStretch(1)
            card_layout.addLayout(head)
            content_layout.addWidget(card)
            return card, card_layout

        def add_hint(parent_layout, text, parent_widget):
            label = QLabel(text, parent_widget)
            label.setObjectName("hintLabel")
            label.setWordWrap(True)
            parent_layout.addWidget(label)
            return label

        def make_form():
            form = QFormLayout()
            form.setContentsMargins(0, 0, 0, 0)
            form.setHorizontalSpacing(14)
            form.setVerticalSpacing(9)
            form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            return form

        def add_row(form, parent_widget, label_text, field):
            label = QLabel(label_text, parent_widget)
            label.setObjectName("fieldLabel")
            form.addRow(label, field)

        def add_group(form, parent_widget, text):
            label = QLabel(text, parent_widget)
            label.setObjectName("groupLabel")
            form.addRow(label)

        def make_slider(parent_widget, minimum, maximum, value, suffix=""):
            slider = QSlider(Qt.Orientation.Horizontal, parent_widget)
            slider.setRange(int(minimum), int(maximum))
            slider.setValue(int(max( minimum, min(maximum, int(value)))))
            slider.setMinimumWidth(220)
            value_label = QLabel("", parent_widget)
            value_label.setObjectName("valueLabel")
            value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            def update_label(v):
                value_label.setText(f"{int(v)}{suffix}")
            slider.valueChanged.connect(update_label)
            update_label(slider.value())
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(10)
            row.addWidget(slider, 1)
            row.addWidget(value_label)
            return slider, value_label, row

        # ================= Страница 1: Скины и вид =================
        view_page, view_layout = make_page()
        card_skins, card_skins_layout = add_card(view_page, view_layout, "СКИНЫ ПЕРСОНАЖА")
        add_hint(
            card_skins_layout,
            "Галерея скинов из папки skins/. Нажми на карточку, чтобы выбрать персонажа для прогулок и спокойного режима.",
            card_skins,
        )
        gallery_scroll = QScrollArea(card_skins)
        gallery_scroll.setWidgetResizable(True)
        gallery_scroll.setFrameShape(QFrame.Shape.NoFrame)
        gallery_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        gallery_scroll.setFixedHeight(250)
        gallery_scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        gallery_host = QWidget()
        gallery_host.setObjectName("content")
        self.skin_grid = QGridLayout(gallery_host)
        self.skin_grid.setContentsMargins(0, 0, 6, 0)
        self.skin_grid.setHorizontalSpacing(10)
        self.skin_grid.setVerticalSpacing(10)
        self.skin_grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        gallery_scroll.setWidget(gallery_host)
        card_skins_layout.addWidget(gallery_scroll)

        skin_actions = QHBoxLayout()
        skin_actions.setContentsMargins(0, 0, 0, 0)
        skin_actions.setSpacing(10)
        self.import_skin_button = QPushButton("＋ Импортировать свой скин…", card_skins)
        self.import_skin_button.setObjectName("accentButton")
        self.import_skin_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_skin_button.clicked.connect(self._import_skin)
        self.skin_status_label = QLabel("", card_skins)
        self.skin_status_label.setObjectName("hintLabel")
        self.skin_status_label.setWordWrap(True)
        skin_actions.addWidget(self.import_skin_button)
        skin_actions.addWidget(self.skin_status_label, 1)
        card_skins_layout.addLayout(skin_actions)
        self._populate_skin_gallery()

        card_look, card_look_layout = add_card(view_page, view_layout, "ВНЕШНИЙ ВИД И ПОВЕДЕНИЕ")
        look_form = make_form()
        try:
            scale_pct = int(round(float(config.get("video_scale") or 0.45) * 100))
        except (TypeError, ValueError):
            scale_pct = 45
        self.scale_slider, _lbl, scale_row = make_slider(card_look, 30, 200, max(30, min(200, scale_pct)), "%")
        scale_label = QLabel("Масштаб персонажа:", card_look)
        scale_label.setObjectName("fieldLabel")
        look_form.addRow(scale_label, scale_row)
        try:
            speed_val = int(round(float(config.get("walk_speed") or DEFAULT_WALK_SPEED)))
        except (TypeError, ValueError):
            speed_val = int(DEFAULT_WALK_SPEED)
        self.speed_slider, _lbl, speed_row = make_slider(card_look, 5, 400, max(5, min(400, speed_val)), " px/с")
        speed_label = QLabel("Скорость ходьбы Shimeji:", card_look)
        speed_label.setObjectName("fieldLabel")
        look_form.addRow(speed_label, speed_row)
        try:
            opacity_pct = int(round(float(config.get("bubble_opacity", 0.94)) * 100))
        except (TypeError, ValueError):
            opacity_pct = 94
        self.opacity_slider, _lbl, opacity_row = make_slider(card_look, 30, 100, max(30, min(100, opacity_pct)), "%")
        opacity_label = QLabel("Прозрачность баббла:", card_look)
        opacity_label.setObjectName("fieldLabel")
        look_form.addRow(opacity_label, opacity_row)
        try:
            bottom_offset_val = int(round(float(config.get("bottom_offset", DEFAULT_BOTTOM_OFFSET))))
        except (TypeError, ValueError):
            bottom_offset_val = DEFAULT_BOTTOM_OFFSET
        self.bottom_offset_slider, _lbl, bottom_offset_row = make_slider(
            card_look, 0, 150, max(0, min(150, bottom_offset_val)), " px"
        )
        self.bottom_offset_slider.setToolTip(
            "Насколько поднять маскота над нижней границей рабочей области экрана (дока)."
        )
        bottom_offset_label = QLabel("Отступ от низа экрана (0–150 px):", card_look)
        bottom_offset_label.setObjectName("fieldLabel")
        look_form.addRow(bottom_offset_label, bottom_offset_row)
        card_look_layout.addLayout(look_form)

        card_greeting, card_greeting_layout = add_card(view_page, view_layout, "СТАРТОВОЕ ПРИВЕТСТВИЕ")
        greeting_form = make_form()
        self.greeting_combo = QComboBox(card_greeting)
        self.greeting_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.greeting_combo.setMinimumContentsLength(12)
        current_greeting = str(config.get("greeting_video") or DEFAULT_GREETING_VIDEO).replace("\\", "/")
        greeting_files = list_video_files()
        if current_greeting not in greeting_files:
            greeting_files.insert(0, current_greeting)
        for path in greeting_files:
            desc = MEME_DESCRIPTIONS.get(path, "")
            label = path
            if desc:
                short = desc.split("—", 1)[-1].strip() if "—" in desc else desc
                if len(short) > 52:
                    short = short[:51].rstrip() + "…"
                label = f"{path}  ·  {short}"
            self.greeting_combo.addItem(label, path)
            self.greeting_combo.setItemData(self.greeting_combo.count() - 1, desc, Qt.ItemDataRole.ToolTipRole)
        idx_greeting = self.greeting_combo.findData(current_greeting)
        self.greeting_combo.setCurrentIndex(idx_greeting if idx_greeting >= 0 else 0)
        add_row(greeting_form, card_greeting, "Приветственное видео:", self.greeting_combo)
        self.greeting_text_edit = QLineEdit(str(config.get("greeting_text") or DEFAULT_GREETING_TEXT), card_greeting)
        self.greeting_text_edit.setPlaceholderText(DEFAULT_GREETING_TEXT)
        add_row(greeting_form, card_greeting, "Текст приветствия:", self.greeting_text_edit)
        card_greeting_layout.addLayout(greeting_form)
        self.safe_mode_check = QCheckBox("Безопасный режим (запретить shell-команды run_command)", card_greeting)
        self.safe_mode_check.setChecked(bool(config.get("safe_mode", False)))
        self.safe_mode_check.setToolTip(
            "Включено: Мэлл выполняет только open_app/open_url/навыки, а run_command блокируется.\n"
            "Выключено: разрешены безопасные bash-команды (опасные по-прежнему запрещены)."
        )
        card_greeting_layout.addWidget(self.safe_mode_check)
        view_layout.addStretch(1)

        # ================= Страница 2: Интеллект (LLM) =================
        llm_page, llm_layout = make_page()
        card_llm, card_llm_layout = add_card(llm_page, llm_layout, "ИНТЕЛЛЕКТ · LLM")
        add_hint(
            card_llm_layout,
            "Единый OpenAI-совместимый формат запросов.\n"
            "• Local — Ollama / llama.cpp / LM Studio (например http://localhost:11434/v1, модель qwen3).\n"
            "• Cloud — любой OpenAI-совместимый API по ключу (OpenAI, DeepSeek, OpenRouter, Groq и др.).\n"
            "• Free — бесплатно без ключа через g4f, а если g4f не установлен — резервный free_url.",
            card_llm,
        )
        llm_form = make_form()
        self.mode_combo = QComboBox(card_llm)
        for mode, label in LLM_MODES:
            self.mode_combo.addItem(label, mode)
        idx = self.mode_combo.findData(resolve_llm_backend(config))
        self.mode_combo.setCurrentIndex(idx if idx >= 0 else 0)
        add_row(llm_form, card_llm, "Режим LLM:", self.mode_combo)

        self.preset_combo = QComboBox(card_llm)
        for key, label, desc in CHARACTER_PRESETS:
            self.preset_combo.addItem(label, key)
            self.preset_combo.setItemData(self.preset_combo.count() - 1, desc, Qt.ItemDataRole.ToolTipRole)
        idx_preset = self.preset_combo.findData(get_character_preset(config))
        self.preset_combo.setCurrentIndex(idx_preset if idx_preset >= 0 else 0)
        add_row(llm_form, card_llm, "Характер Мэлла:", self.preset_combo)

        add_group(llm_form, card_llm, "LOCAL · ЛОКАЛЬНАЯ МОДЕЛЬ")
        self.local_url_edit = QLineEdit(str(config.get("local_url") or DEFAULT_LOCAL_URL), card_llm)
        self.local_url_edit.setPlaceholderText(DEFAULT_LOCAL_URL)
        self.local_model_edit = QLineEdit(str(config.get("local_model") or DEFAULT_LOCAL_MODEL), card_llm)
        self.local_model_edit.setPlaceholderText(DEFAULT_LOCAL_MODEL)
        add_row(llm_form, card_llm, "Local URL:", self.local_url_edit)
        add_row(llm_form, card_llm, "Local модель:", self.local_model_edit)

        add_group(llm_form, card_llm, "CLOUD · ОБЛАЧНЫЙ API")
        self.cloud_url_edit = QLineEdit(str(config.get("cloud_url") or DEFAULT_CLOUD_URL), card_llm)
        self.cloud_url_edit.setPlaceholderText("https://api.openai.com/v1 или https://openrouter.ai/api/v1")
        self.cloud_model_edit = QLineEdit(str(config.get("cloud_model") or DEFAULT_CLOUD_MODEL), card_llm)
        self.cloud_model_edit.setPlaceholderText("gpt-4o-mini / deepseek-chat / llama-3.3-70b-versatile")
        self.cloud_key_edit = QLineEdit(str(config.get("cloud_api_key") or ""), card_llm)
        self.cloud_key_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.cloud_key_edit.setPlaceholderText("sk-... (хранится в config.json)")
        add_row(llm_form, card_llm, "Cloud URL:", self.cloud_url_edit)
        add_row(llm_form, card_llm, "Cloud модель:", self.cloud_model_edit)
        add_row(llm_form, card_llm, "Cloud API-ключ:", self.cloud_key_edit)

        add_group(llm_form, card_llm, "FREE · БЕЗ КЛЮЧА (G4F)")
        self.free_url_edit = QLineEdit(str(config.get("free_url") or DEFAULT_FREE_URL), card_llm)
        self.free_url_edit.setPlaceholderText(DEFAULT_FREE_URL)
        self.free_model_edit = QLineEdit(str(config.get("free_model") or DEFAULT_FREE_MODEL), card_llm)
        self.free_model_edit.setPlaceholderText(DEFAULT_FREE_MODEL)
        add_row(llm_form, card_llm, "Free URL (резерв):", self.free_url_edit)
        add_row(llm_form, card_llm, "Free модель (g4f):", self.free_model_edit)
        card_llm_layout.addLayout(llm_form)

        test_row = QHBoxLayout()
        test_row.setContentsMargins(0, 0, 0, 0)
        test_row.setSpacing(10)
        self.test_button = QPushButton("⚡ Проверить соединение", card_llm)
        self.test_button.setObjectName("accentButton")
        self.test_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_button.clicked.connect(self._test_connection)
        self.test_result_label = QLabel("", card_llm)
        self.test_result_label.setObjectName("testResult")
        self.test_result_label.setWordWrap(True)
        test_row.addWidget(self.test_button, 0)
        test_row.addWidget(self.test_result_label, 1)
        card_llm_layout.addLayout(test_row)

        self.note_label = QLabel("", card_llm)
        self.note_label.setObjectName("noteLabel")
        self.note_label.setWordWrap(True)
        card_llm_layout.addWidget(self.note_label)
        llm_layout.addStretch(1)

        # ================= Страница 3: Голос и звук =================
        voice_page, voice_layout = make_page()
        card_mic, card_mic_layout = add_card(voice_page, voice_layout, "МИКРОФОН")
        mic_form = make_form()
        self.mic_combo = QComboBox(card_mic)
        self.mic_combo.addItem("Системный по умолчанию", None)
        try:
            devices = sd.query_devices()
            for idx_dev, dev in enumerate(devices):
                try:
                    max_in = int(dev.get("max_input_channels", 0))
                except Exception:
                    max_in = 0
                if max_in > 0:
                    name = str(dev.get("name") or f"Устройство {idx_dev}")
                    self.mic_combo.addItem(f"#{idx_dev} · {name}", idx_dev)
        except Exception as e:
            print(f"[Настройки] Не удалось получить список микрофонов: {e}")
        saved_mic = config.get("mic_device")
        idx_mic = -1
        try:
            if saved_mic is not None and str(saved_mic) != "":
                idx_mic = self.mic_combo.findData(int(saved_mic))
        except (TypeError, ValueError):
            idx_mic = -1
        self.mic_combo.setCurrentIndex(idx_mic if idx_mic >= 0 else 0)
        add_row(mic_form, card_mic, "Устройство ввода:", self.mic_combo)
        card_mic_layout.addLayout(mic_form)
        add_hint(card_mic_layout, "Микрофон используется для распознавания речи (Google Speech Recognition, ru-RU).", card_mic)

        card_phrases, card_phrases_layout = add_card(voice_page, voice_layout, "КОДОВЫЕ ФРАЗЫ АКТИВАЦИИ")
        phrases = []
        if config.get("wake_phrase"):
            phrases.append(str(config.get("wake_phrase")))
        if isinstance(config.get("wake_phrases"), (list, tuple)):
            for p in config.get("wake_phrases"):
                if p and str(p) not in phrases:
                    phrases.append(str(p))
        if not phrases:
            phrases = ["мелстрой"]
        self.phrases_edit = QPlainTextEdit(card_phrases)
        self.phrases_edit.setPlainText("\n".join(phrases))
        self.phrases_edit.setFixedHeight(88)
        self.phrases_edit.setPlaceholderText("мелстрой\nэй мелл\nмэллер")
        add_row_hint = add_hint(
            card_phrases_layout,
            "Одна фраза на строку. При точном совпадении Мэлл просыпается и играет 09.mp4 («Чё»).",
            card_phrases,
        )
        card_phrases_layout.addWidget(self.phrases_edit)

        card_sound, card_sound_layout = add_card(voice_page, voice_layout, "ГРОМКОСТЬ И АВТОЗАПУСК")
        sound_form = make_form()
        try:
            volume_val = int(float(config.get("voice_volume", 100)))
        except (TypeError, ValueError):
            volume_val = 100
        self.volume_slider, _lbl, volume_row = make_slider(card_sound, 0, 100, max(0, min(100, volume_val)), "%")
        volume_label = QLabel("Громкость голоса Мэлла:", card_sound)
        volume_label.setObjectName("fieldLabel")
        sound_form.addRow(volume_label, volume_row)
        card_sound_layout.addLayout(sound_form)
        self.autostart_check = QCheckBox("Запускать Mellper автоматически при входе в систему", card_sound)
        self.autostart_check.setChecked(bool(config.get("autostart", False)))
        card_sound_layout.addWidget(self.autostart_check)
        add_hint(card_sound_layout, "Автозапуск создаёт запись в ~/.config/autostart (Linux), реестре Run (Windows) или LaunchAgents (macOS).", card_sound)
        voice_layout.addStretch(1)

        # ================= Страница 4: Интеграции и навыки =================
        integ_page, integ_layout = make_page()
        telegram_cfg = config.get("telegram") if isinstance(config.get("telegram"), dict) else {}
        card_tg, card_tg_layout = add_card(integ_page, integ_layout, "TELEGRAM · ОТЛОЖЕННЫЕ СООБЩЕНИЯ")
        tg_form = make_form()
        self.telegram_enabled_check = QCheckBox("Включить фоновый клиент Telegram (Telethon)", card_tg)
        self.telegram_enabled_check.setChecked(bool(telegram_cfg.get("enabled", False)))
        card_tg_layout.addWidget(self.telegram_enabled_check)
        self.tg_api_id_edit = QLineEdit(str(telegram_cfg.get("api_id") or ""), card_tg)
        self.tg_api_id_edit.setPlaceholderText("1234567")
        self.tg_api_hash_edit = QLineEdit(str(telegram_cfg.get("api_hash") or ""), card_tg)
        self.tg_api_hash_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.tg_api_hash_edit.setPlaceholderText("api_hash из my.telegram.org")
        add_row(tg_form, card_tg, "api_id:", self.tg_api_id_edit)
        add_row(tg_form, card_tg, "api_hash:", self.tg_api_hash_edit)
        self.tg_contacts_edit = QPlainTextEdit(card_tg)
        try:
            contacts_obj = telegram_cfg.get("contacts") if isinstance(telegram_cfg.get("contacts"), dict) else {}
            self.tg_contacts_edit.setPlainText(json.dumps(contacts_obj, ensure_ascii=False, indent=2))
        except Exception:
            self.tg_contacts_edit.setPlainText("{}")
        self.tg_contacts_edit.setFixedHeight(86)
        self.tg_contacts_edit.setPlaceholderText('{"сестра": "@username"}')
        add_row(tg_form, card_tg, "Контакты (JSON):", self.tg_contacts_edit)
        card_tg_layout.addLayout(tg_form)
        add_hint(
            card_tg_layout,
            'Словарь контактов: {"сестра": "@username"}. Навык schedule_telegram_message отправляет сообщение в нужное время, '
            "отвечает мемом 08.mp4 «Хорошо, братишка!», а при прочтении включает 31.mp4 «Прочитано 😏».",
            card_tg,
        )

        steam_cfg = config.get("steam") if isinstance(config.get("steam"), dict) else {}
        card_steam, card_steam_layout = add_card(integ_page, integ_layout, "STEAM · СТАТУС ДРУЗЕЙ")
        steam_form = make_form()
        self.steam_api_key_edit = QLineEdit(str(steam_cfg.get("api_key") or ""), card_steam)
        self.steam_api_key_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.steam_api_key_edit.setPlaceholderText("Steam Web API key (необязательно)")
        add_row(steam_form, card_steam, "Steam API-ключ:", self.steam_api_key_edit)
        self.steam_friends_edit = QPlainTextEdit(card_steam)
        try:
            friends_obj = steam_cfg.get("friends") if isinstance(steam_cfg.get("friends"), dict) else {}
            self.steam_friends_edit.setPlainText(json.dumps(friends_obj, ensure_ascii=False, indent=2))
        except Exception:
            self.steam_friends_edit.setPlainText("{}")
        self.steam_friends_edit.setFixedHeight(86)
        self.steam_friends_edit.setPlaceholderText('{"ishachok": "76561198000000000"}')
        add_row(steam_form, card_steam, "Друзья (JSON):", self.steam_friends_edit)
        card_steam_layout.addLayout(steam_form)
        add_hint(
            card_steam_layout,
            'Словарь друзей: {"ishachok": "7656..."}. Навык check_steam_friend откроет окно друзей/профиль Steam и '
            "скажет в баббле, во что играет друг (Web API GetPlayerSummaries или парсинг profile_in_game_name).",
            card_steam,
        )

        card_hotkeys, card_hotkeys_layout = add_card(integ_page, integ_layout, "ГОРЯЧИЕ КЛАВИШИ")
        hotkeys_cfg = config.get("hotkeys") if isinstance(config.get("hotkeys"), dict) else {}
        hotkey_form = make_form()
        self.hotkey_toggle_edit = QLineEdit(str(hotkeys_cfg.get("toggle_window") or "Ctrl+Alt+M"), card_hotkeys)
        self.hotkey_toggle_edit.setPlaceholderText("Ctrl+Alt+M")
        self.hotkey_settings_edit = QLineEdit(str(hotkeys_cfg.get("open_settings") or "Ctrl+Alt+S"), card_hotkeys)
        self.hotkey_settings_edit.setPlaceholderText("Ctrl+Alt+S")
        add_row(hotkey_form, card_hotkeys, "Показать / скрыть Мэлла:", self.hotkey_toggle_edit)
        add_row(hotkey_form, card_hotkeys, "Открыть настройки:", self.hotkey_settings_edit)
        card_hotkeys_layout.addLayout(hotkey_form)
        add_hint(
            card_hotkeys_layout,
            "Глобальные горячие клавиши работают, если установлен пакет pynput (необязательно): pip install pynput. "
            "Формат: Ctrl+Alt+M.",
            card_hotkeys,
        )

        card_apps, card_apps_layout = add_card(integ_page, integ_layout, "ПРИЛОЖЕНИЯ")
        apps_row = QHBoxLayout()
        apps_row.setContentsMargins(0, 0, 0, 0)
        apps_row.setSpacing(10)
        self.reindex_button = QPushButton("↻ Переиндексировать приложения", card_apps)
        self.reindex_button.setObjectName("accentButton")
        self.reindex_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reindex_button.clicked.connect(self._reindex_apps)
        self.reindex_label = QLabel(f"В индексе: {len(INSTALLED_APPS)} приложений", card_apps)
        self.reindex_label.setObjectName("hintLabel")
        apps_row.addWidget(self.reindex_button)
        apps_row.addWidget(self.reindex_label, 1)
        card_apps_layout.addLayout(apps_row)
        add_hint(card_apps_layout, "Повторно сканирует .desktop / .lnk / .app, чтобы open_app находил новые программы.", card_apps)
        integ_layout.addStretch(1)

        # ----- Нижние кнопки -----
        button_row = QHBoxLayout()
        button_row.setContentsMargins(0, 2, 0, 0)
        button_row.setSpacing(10)
        button_row.addStretch(1)
        cancel_button = QPushButton("Отмена", panel)
        cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_button.clicked.connect(self.reject)
        ok_button = QPushButton("Сохранить", panel)
        ok_button.setObjectName("primaryButton")
        ok_button.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.accept)
        button_row.addWidget(cancel_button)
        button_row.addWidget(ok_button)
        panel_layout.addLayout(button_row)

        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.setCurrentRow(0)

        # Обновление заметки и живое превью прозрачности баббла.
        for edit in (self.local_url_edit, self.local_model_edit, self.cloud_url_edit,
                     self.cloud_model_edit, self.free_url_edit, self.free_model_edit):
            edit.textChanged.connect(self._update_note)
        self.mode_combo.currentIndexChanged.connect(self._update_note)
        self._update_note()

    # ---------- Галерея скинов ----------
    def _populate_skin_gallery(self):
        while self.skin_grid.count():
            item = self.skin_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._skin_cards = {}
        cards = []
        classic_preview = resource_path("assets", "mascot.png")
        cards.append(SkinCard("", "Классический", "[Видео-мемы]", classic_preview, animated=False, parent=self))
        for skin in list_skins():
            skin_id = str(skin.get("id") or "")
            name = str(skin.get("name") or skin_id or "Скин")
            animated = str(skin.get("type") or "").lower() == "animated"
            badge = "[Анимированный]" if animated else "[Статичный]"
            preview = skin_asset_path(skin, "preview", "preview.png")
            if not os.path.isfile(preview):
                preview = skin_asset_path(skin, "file", "preview.png")
            cards.append(SkinCard(skin_id, name, badge, preview, animated=animated, parent=self))
        for idx, card in enumerate(cards):
            self._skin_cards[card.skin_id] = card
            card.clicked.connect(self._select_skin)
            self.skin_grid.addWidget(card, idx // 3, idx % 3)
        self._select_skin(self._selected_skin if self._selected_skin in self._skin_cards else "")

    def _select_skin(self, skin_id):
        skin_id = str(skin_id or "")
        if skin_id not in self._skin_cards:
            skin_id = ""
        self._selected_skin = skin_id
        for sid, card in self._skin_cards.items():
            card.set_selected(sid == skin_id)

    def _import_skin(self):
        path, _filter = QFileDialog.getOpenFileName(
            self,
            "Импорт скина Mellper",
            os.path.expanduser("~"),
            "Изображения и архивы (*.png *.jpg *.jpeg *.webp *.gif *.zip);;Все файлы (*)",
        )
        if not path:
            return
        try:
            skins_root = resolve_path("skins")
            os.makedirs(skins_root, exist_ok=True)
            base = os.path.splitext(os.path.basename(path))[0]
            slug = re.sub(r"[^a-zA-Z0-9а-яА-ЯёЁ_-]+", "_", base).strip("_").lower() or "custom_skin"
            if slug.isascii():
                skin_id = slug
            else:
                skin_id = transliterate(slug) or "custom_skin"
            skin_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", skin_id).strip("_") or "custom_skin"
            candidate = skin_id
            n = 2
            while os.path.exists(os.path.join(skins_root, candidate)):
                candidate = f"{skin_id}_{n}"
                n += 1
            skin_id = candidate
            target_dir = os.path.join(skins_root, skin_id)
            os.makedirs(target_dir, exist_ok=True)

            if path.lower().endswith(".zip"):
                import zipfile
                with zipfile.ZipFile(path, "r") as zf:
                    for member in zf.namelist():
                        member_path = os.path.abspath(os.path.join(target_dir, member))
                        if not member_path.startswith(os.path.abspath(target_dir) + os.sep):
                            continue
                        if member.endswith("/"):
                            os.makedirs(member_path, exist_ok=True)
                        else:
                            os.makedirs(os.path.dirname(member_path), exist_ok=True)
                            with zf.open(member) as src, open(member_path, "wb") as dst:
                                shutil.copyfileobj(src, dst)
                meta_path = os.path.join(target_dir, "skin.json")
                if not os.path.isfile(meta_path):
                    image_files = [
                        f for f in os.listdir(target_dir)
                        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif"))
                    ]
                    if not image_files:
                        raise ValueError("В архиве нет изображения скина или skin.json")
                    file_name = image_files[0]
                    is_anim = file_name.lower().endswith(".gif")
                    meta = {
                        "id": skin_id, "name": base, "type": "animated" if is_anim else "static",
                        "subtype": "gif" if is_anim else "png", "file": file_name, "preview": file_name,
                    }
                    with open(meta_path, "w", encoding="utf-8") as f:
                        json.dump(meta, f, ensure_ascii=False, indent=2)
                else:
                    with open(meta_path, "r", encoding="utf-8") as f:
                        meta = json.load(f)
                    meta["id"] = skin_id
                    meta.setdefault("name", base)
                    with open(meta_path, "w", encoding="utf-8") as f:
                        json.dump(meta, f, ensure_ascii=False, indent=2)
            else:
                ext = os.path.splitext(path)[1].lower() or ".png"
                file_name = "sprite" + ext
                shutil.copyfile(path, os.path.join(target_dir, file_name))
                is_anim = ext in (".gif",)
                # Превью: PNG из выбранного изображения (или тот же файл).
                pix = QPixmap(path)
                preview_name = "preview.png"
                if not pix.isNull() and pix.save(os.path.join(target_dir, preview_name), "PNG"):
                    pass
                else:
                    shutil.copyfile(path, os.path.join(target_dir, preview_name))
                meta = {
                    "id": skin_id,
                    "name": base,
                    "type": "animated" if is_anim else "static",
                    "subtype": "gif" if is_anim else ext.lstrip("."),
                    "file": file_name,
                    "preview": preview_name,
                    "width": pix.width() if not pix.isNull() else 0,
                    "height": pix.height() if not pix.isNull() else 0,
                }
                with open(os.path.join(target_dir, "skin.json"), "w", encoding="utf-8") as f:
                    json.dump(meta, f, ensure_ascii=False, indent=2)

            self._selected_skin = skin_id
            self._populate_skin_gallery()
            self.skin_status_label.setText(f"Скин «{base}» импортирован в skins/{skin_id}.")
        except Exception as e:
            QMessageBox.warning(self, "Импорт скина", f"Не удалось импортировать скин:\n{e}")

    # ---------- Проверка LLM ----------
    def _current_llm_config(self):
        cfg = copy.deepcopy(self._original_config)
        cfg.update({
            "llm_mode": self.mode_combo.currentData() or "local",
            "local_url": self.local_url_edit.text().strip() or DEFAULT_LOCAL_URL,
            "local_model": self.local_model_edit.text().strip() or DEFAULT_LOCAL_MODEL,
            "cloud_url": self.cloud_url_edit.text().strip(),
            "cloud_model": self.cloud_model_edit.text().strip(),
            "cloud_api_key": self.cloud_key_edit.text().strip(),
            "free_url": self.free_url_edit.text().strip() or DEFAULT_FREE_URL,
            "free_model": self.free_model_edit.text().strip() or DEFAULT_FREE_MODEL,
        })
        try:
            timeout = float(cfg.get("llm_timeout_sec") or DEFAULT_LOCAL_TIMEOUT_SEC)
        except (TypeError, ValueError):
            timeout = DEFAULT_LOCAL_TIMEOUT_SEC
        cfg["llm_timeout_sec"] = max(5.0, min(timeout, 15.0))
        return cfg

    def _set_test_result(self, text, state=""):
        self.test_result_label.setText(text)
        self.test_result_label.setProperty("state", state)
        style = self.test_result_label.style()
        if style is not None:
            style.unpolish(self.test_result_label)
            style.polish(self.test_result_label)
        self.test_result_label.update()

    def _test_connection(self):
        if self._test_thread is not None and self._test_thread.is_alive():
            return
        self.test_button.setEnabled(False)
        self._set_test_result("Проверяю соединение…", "")
        cfg = self._current_llm_config()
        self._test_result = None

        def _worker():
            try:
                message = call_llm(
                    [{"role": "user", "content": "Ответь одним словом: ок"}],
                    cfg,
                    tools=None,
                    temperature=0.0,
                )
                content = strip_thinking(message.get("content") or "").strip()
                self._test_result = (True, content[:160] or "пустой ответ модели")
            except Exception as e:
                self._test_result = (False, str(e))

        self._test_thread = threading.Thread(target=_worker, daemon=True)
        self._test_thread.start()
        if self._test_timer is not None:
            try:
                self._test_timer.stop()
            except Exception:
                pass
        self._test_timer = QTimer(self)
        self._test_timer.setInterval(120)
        self._test_timer.timeout.connect(self._poll_test_connection)
        self._test_timer.start()

    def _poll_test_connection(self):
        if self._test_result is None:
            if self._test_thread is not None and not self._test_thread.is_alive():
                self._test_result = (False, "тест завершился без ответа")
            else:
                return
        if self._test_timer is not None:
            self._test_timer.stop()
            self._test_timer = None
        self.test_button.setEnabled(True)
        ok, detail = self._test_result
        self._test_result = None
        if ok:
            self._set_test_result(f"Соединение OK · ответ: {detail}", "ok")
        else:
            self._set_test_result(f"Ошибка соединения: {truncate_status(detail, 180)}", "error")

    # ---------- Интеграции ----------
    def _reindex_apps(self):
        self.reindex_button.setEnabled(False)
        self.reindex_label.setText("Сканирую приложения…")
        QApplication.processEvents()
        try:
            apps = refresh_installed_apps(force=True)
            self.reindex_label.setText(f"Готово: найдено {len(apps)} приложений.")
        except Exception as e:
            self.reindex_label.setText(f"Ошибка переиндексации: {e}")
        finally:
            self.reindex_button.setEnabled(True)

    @staticmethod
    def _parse_json_dict(text, label):
        raw = str(text or "").strip()
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except Exception as e:
            raise ValueError(f"{label}: некорректный JSON — {e}")
        if not isinstance(data, dict):
            raise ValueError(f"{label}: ожидается JSON-объект вида {{\"имя\": \"значение\"}}")
        result = {}
        for k, v in data.items():
            key = str(k).strip()
            if key:
                result[key] = str(v).strip() if not isinstance(v, (int, float)) else str(v)
        return result

    def accept(self):
        try:
            self.values()
        except ValueError as e:
            QMessageBox.warning(self, "Проверь настройки", str(e))
            return
        if self._test_timer is not None:
            try:
                self._test_timer.stop()
            except Exception:
                pass
            self._test_timer = None
        super().accept()

    def eventFilter(self, obj, event):
        """Перетаскивание окна без системной рамки за заголовок."""
        etype = event.type()
        if etype == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            return True
        if etype == QEvent.Type.MouseMove and self._drag_offset is not None:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            return True
        if etype == QEvent.Type.MouseButtonRelease:
            self._drag_offset = None
            return True
        return super().eventFilter(obj, event)

    def _update_note(self, *_args):
        mode = self.mode_combo.currentData() or "local"
        if mode == "local":
            text = (
                f"Сейчас: POST {_chat_completions_url(self.local_url_edit.text() or DEFAULT_LOCAL_URL)} "
                f"с моделью «{self.local_model_edit.text().strip() or DEFAULT_LOCAL_MODEL}». "
                "Для Ollama: ollama pull qwen3 && ollama serve."
            )
        elif mode == "cloud":
            text = (
                f"Сейчас: POST {_chat_completions_url(self.cloud_url_edit.text()) or '…'} "
                f"с моделью «{self.cloud_model_edit.text().strip() or 'не задана'}» и Bearer-ключом."
            )
        else:
            text = (
                f"Сейчас: g4f без ключа (модель «{self.free_model_edit.text().strip() or DEFAULT_FREE_MODEL}»); "
                f"если g4f недоступен — бесплатный POST {_chat_completions_url(self.free_url_edit.text() or DEFAULT_FREE_URL)}."
            )
        self.note_label.setText(text)

    def values(self):
        phrases = [
            " ".join(line.split())
            for line in self.phrases_edit.toPlainText().replace(",", "\n").splitlines()
            if line.strip()
        ]
        # Убираем дубли, сохраняя порядок.
        unique_phrases = []
        for phrase in phrases:
            low = phrase.lower()
            if low and low not in [p.lower() for p in unique_phrases]:
                unique_phrases.append(phrase)
        if not unique_phrases:
            unique_phrases = ["мелстрой"]
        wake_phrase = unique_phrases[0].lower()
        wake_phrases = [p.lower() for p in unique_phrases[1:]]

        telegram_contacts = self._parse_json_dict(self.tg_contacts_edit.toPlainText(), "Telegram-контакты")
        steam_friends = self._parse_json_dict(self.steam_friends_edit.toPlainText(), "Steam-друзья")

        old_tg = self._original_config.get("telegram") if isinstance(self._original_config.get("telegram"), dict) else {}
        telegram_cfg = dict(old_tg)
        telegram_cfg.update({
            "enabled": bool(self.telegram_enabled_check.isChecked()),
            "api_id": self.tg_api_id_edit.text().strip(),
            "api_hash": self.tg_api_hash_edit.text().strip(),
            "contacts": telegram_contacts,
        })
        old_steam = self._original_config.get("steam") if isinstance(self._original_config.get("steam"), dict) else {}
        steam_cfg = dict(old_steam)
        steam_cfg.update({
            "api_key": self.steam_api_key_edit.text().strip(),
            "friends": steam_friends,
        })
        mic_data = self.mic_combo.currentData()
        try:
            mic_device = int(mic_data) if mic_data is not None else None
        except (TypeError, ValueError):
            mic_device = None

        return {
            "wake_phrase": wake_phrase,
            "wake_phrases": wake_phrases,
            "walk_speed": float(self.speed_slider.value()),
            "video_scale": round(float(self.scale_slider.value()) / 100.0, 2),
            "bubble_opacity": round(float(self.opacity_slider.value()) / 100.0, 2),
            "bottom_offset": int(self.bottom_offset_slider.value()),
            "skin": self._selected_skin or "",
            "greeting_video": self.greeting_combo.currentData() or DEFAULT_GREETING_VIDEO,
            "greeting_text": self.greeting_text_edit.text().strip() or DEFAULT_GREETING_TEXT,
            "safe_mode": bool(self.safe_mode_check.isChecked()),
            "llm_mode": self.mode_combo.currentData() or "local",
            "character_preset": self.preset_combo.currentData() or "derzky",
            "local_url": self.local_url_edit.text().strip() or DEFAULT_LOCAL_URL,
            "local_model": self.local_model_edit.text().strip() or DEFAULT_LOCAL_MODEL,
            "cloud_url": self.cloud_url_edit.text().strip(),
            "cloud_model": self.cloud_model_edit.text().strip(),
            "cloud_api_key": self.cloud_key_edit.text().strip(),
            "free_url": self.free_url_edit.text().strip() or DEFAULT_FREE_URL,
            "free_model": self.free_model_edit.text().strip() or DEFAULT_FREE_MODEL,
            "mic_device": mic_device,
            "voice_volume": int(self.volume_slider.value()),
            "autostart": bool(self.autostart_check.isChecked()),
            "telegram": telegram_cfg,
            "steam": steam_cfg,
            "hotkeys": {
                "toggle_window": self.hotkey_toggle_edit.text().strip(),
                "open_settings": self.hotkey_settings_edit.text().strip(),
            },
        }


class BrainSignals(QObject):
    # (путь к видео, текст облачка, максимальная длительность в секундах; 0 = полный мем)
    play_meme = pyqtSignal(str, str, float)
    # (текст статуса, длительность мс) — короткое облачко без смены видео.
    show_status = pyqtSignal(str, int)
    # (x, y, w, h, duration_ms) — неоновая рамка-оверлей для find_on_screen.
    highlight_region = pyqtSignal(int, int, int, int, int)
    # Запросы из фоновых потоков (горячие клавиши) в GUI-поток.
    open_settings_requested = pyqtSignal()
    toggle_visibility_requested = pyqtSignal()


class MellOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.load_configs()
        self.audio = AudioEngine()
        self.audio.set_volume(self.config.get("voice_volume", 100))
        self.signals = BrainSignals()
        self.signals.play_meme.connect(self.start_video)
        self.signals.show_status.connect(self.show_status_bubble)
        self.signals.highlight_region.connect(self.show_highlight_region)
        self.signals.open_settings_requested.connect(self.open_settings)
        self.signals.toggle_visibility_requested.connect(self._toggle_visibility)
        self._highlight_overlay = None
        self.hotkey_manager = HotkeyManager()

        # Скины персонажа: статичные PNG и зацикленные анимации (WebP/GIF).
        self.skins = list_skins()
        self.skins_by_id = {s["id"]: s for s in self.skins}
        self.skin_movie = None
        self._loaded_skin_id = None
        self._skin_scaled_pixmap = QPixmap()
        self._skin_applied_mirror = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Mellper")
        self.setWindowIcon(make_tray_icon())

        # Niri (Wayland): self.move() не двигает окно, поэтому ходим через IPC niri.
        self._niri_mode = self._niri_probe()
        self._niri_id = None
        self._niri_geom = None            # (x, y, width, height) из niri msg -j windows
        self._niri_geom_time = 0.0
        self._niri_output_size = None     # (width, height) из focused-output
        self._niri_output_checked = 0.0
        # Локальные координаты окна. Под Niri синхронизируются с реальной
        # геометрией окна, чтобы физика не «прыгала» в (0, 0) после перетаскивания.
        self.pos_x = 0.0
        self.pos_y = 0.0
        self._pos_synced = False

        # Минимальные отступы: окно строго по маскоту и бабблу, чтобы не
        # перекрывать клики по рабочему столу (Wayland / Niri).
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(2, 2, 2, 2)
        self.layout.setSpacing(2)

        self.bubble = SpeechBubble(self)
        self.bubble.set_opacity(self.config.get("bubble_opacity", 0.94))
        self.bubble.hide()
        self.layout.addWidget(self.bubble, 0, Qt.AlignmentFlag.AlignHCenter)

        self.video_label = QLabel()
        self.layout.addWidget(self.video_label)

        # Все дочерние виджеты прозрачны для мыши: клики (ЛКМ/ПКМ) всегда
        # попадают в главное окно MellOverlay, а не в QLabel/облачко.
        for _widget in (
            self.video_label,
            self.bubble,
            self.bubble.label,
            self.bubble.badge,
        ):
            _widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        self.cap = None
        self.is_playing_reaction = False
        self.reaction_max_duration = None
        self.reaction_deadline = None
        self.last_activity = time.time()

        # --- Shimeji: машина состояний и физика ---
        self.walk_state = "IDLE"                 # IDLE | WALK_LEFT | WALK_RIGHT
        self.vx = 0.0                            # горизонтальная скорость (бросок/скольжение)
        self.vy = 0.0                            # вертикальная скорость (бросок/падение)
        self.on_ground = True                    # стоит ли на нижней границе экрана
        self.dragging = False                    # пауза Shimeji на время перетаскивания
        self._system_moving = False              # True, если перемещает композитор (startSystemMove)
        self._context_menu_guard = 0.0
        self.drag_offset = None
        self.drag_last_pos = None                # последняя глобальная позиция курсора (ручной драг)
        self.drag_samples = []
        # На Linux/Wayland (Niri) startSystemMove перехватывает мышь у композитора
        # и ломает mouseReleaseEvent — таскаем окно вручную через IPC.
        _platform = QApplication.platformName().lower()
        self._manual_wayland_drag = (
            sys.platform.startswith("linux")
            and (_platform.startswith("wayland")
                 or bool(os.environ.get("WAYLAND_DISPLAY")))
        )
        self.agent_busy = False                  # распознавание речи / запрос к LLM
        self.is_dialog_open = False
        self._last_tick = time.monotonic()
        self._greeting_bubble_active = False
        self.next_state_change = time.monotonic() + random.uniform(1.5, 3.5)

        # Таймер автоскрытия статусного баббла (переключение режима LLM и т.п.).
        self.bubble_timer = QTimer(self)
        self.bubble_timer.setSingleShot(True)
        self.bubble_timer.timeout.connect(self._hide_status_bubble)

        self.frame_timer = QTimer(self)
        self.frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.frame_timer.timeout.connect(self.tick)
        self.frame_timer.start(33)

        # Страховка для Wayland/Niri: композитор может «съесть» mouseReleaseEvent
        # при нативном перемещении окна — сами завершаем перетаскивание.
        self.drag_watch_timer = QTimer(self)
        self.drag_watch_timer.timeout.connect(self._check_drag_release)
        self.drag_watch_timer.start(50)

        self.idle_timer = QTimer(self)
        self.idle_timer.timeout.connect(self.check_idle)
        self.idle_timer.start(5000)

        # --- Этап 2: интеграции (Telegram/Steam/OCR) и горячие клавиши ---
        _RUNTIME["signals"] = self.signals
        _RUNTIME["overlay"] = self
        self.telegram_service = TelegramService(
            lambda: self.config,
            on_meme=lambda video, text, duration=0.0: self.signals.play_meme.emit(video, text, float(duration)),
            on_status=lambda text, duration_ms=3500: self.signals.show_status.emit(text, int(duration_ms)),
        )
        _RUNTIME["telegram"] = self.telegram_service
        if self.telegram_service.is_enabled():
            self.telegram_service.start()
        self._start_hotkeys()

        self.start_idle_loop()
        self.setup_tray()
        threading.Thread(target=self.preload_audio, daemon=True).start()
        threading.Thread(target=self.voice_worker, daemon=True).start()
        # Стартовое приветствие: появляемся на нижней панели, играем мем и баббл.
        QTimer.singleShot(150, self.play_greeting)

    @property
    def is_dragging(self):
        """Совместимый алиас для self.dragging (используется физикой Shimeji)."""
        return self.dragging

    @is_dragging.setter
    def is_dragging(self, value):
        self.dragging = bool(value)

    # ---------- Трей ----------

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(make_tray_icon(), self)
        self.tray_icon.setToolTip("Mellper — десктоп-маскот")
        tray_menu = QMenu(self)
        style_menu(tray_menu)
        add_menu_header(tray_menu)
        settings_act = QAction("Настройки", self)
        settings_act.triggered.connect(self.open_settings)
        quit_act = QAction("Выход", self)
        quit_act.triggered.connect(self.quit_app)
        tray_menu.addAction(settings_act)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_act)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_settings()

    def quit_app(self):
        try:
            if self.skin_movie is not None:
                self.skin_movie.stop()
            if getattr(self, "telegram_service", None) is not None:
                self.telegram_service.stop()
            if getattr(self, "hotkey_manager", None) is not None:
                self.hotkey_manager.stop()
            if getattr(self, "tray_icon", None) is not None:
                self.tray_icon.hide()
        except Exception:
            pass
        QApplication.quit()

    def _start_hotkeys(self):
        hotkeys = self.config.get("hotkeys") if isinstance(self.config.get("hotkeys"), dict) else {}
        actions = {
            "toggle_window": lambda: self.signals.toggle_visibility_requested.emit(),
            "open_settings": lambda: self.signals.open_settings_requested.emit(),
        }
        try:
            self.hotkey_manager.start(hotkeys, actions)
        except Exception as e:
            print(f"[Горячие клавиши] {e}")

    def _toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def show_highlight_region(self, x, y, width, height, duration_ms=3000):
        """Неоновая рамка поверх найденного OCR-элемента + наведение курсора."""
        try:
            old = self._highlight_overlay
            if old is not None:
                try:
                    old.close()
                except Exception:
                    pass
            rect = QRect(int(x), int(y), max(8, int(width)), max(8, int(height)))
            center = rect.center()
            try:
                QCursor.setPos(center.x(), center.y())
            except Exception:
                pass
            overlay = NeonHighlightOverlay(rect, int(duration_ms))
            self._highlight_overlay = overlay
            overlay.show()
            overlay.raise_()
        except Exception as e:
            print(f"[Экран] Не удалось показать неоновую рамку: {e}")

    def agree_video(self):
        return self.config.get("agree_video") or AGREE_VIDEO

    def deny_video(self):
        return self.config.get("deny_video") or DENY_VIDEO

    def greeting_video(self):
        return self.config.get("greeting_video") or DEFAULT_GREETING_VIDEO

    def greeting_text(self):
        return str(self.config.get("greeting_text") or DEFAULT_GREETING_TEXT).strip() or DEFAULT_GREETING_TEXT

    def all_audio_paths(self):
        video_paths = set()
        for key in ("wake_video", "fallback_video", "idle_loop_video"):
            if self.memes.get(key):
                video_paths.add(self.memes[key])
        video_paths.update(self.memes.get("idle_random_videos", []))
        for item in self.memes.get("reactions", []):
            if item.get("file"):
                video_paths.add(item["file"])
        video_paths.update(p for p in (self.agree_video(), self.deny_video(), self.greeting_video()) if p)
        return [resolve_path(_audio_path_for(p)) for p in sorted(video_paths)]

    def preload_audio(self):
        self.audio.preload(self.all_audio_paths())

    def load_configs(self):
        """Читает config.json и memes.json из папки данных.

        Если их ещё нет (первый запуск PyInstaller-сборки), копирует примеры
        из встроенных ресурсов (_MEIPASS) рядом с исполняемым файлом.
        """
        config_path = resolve_path("config.json")
        memes_path = resolve_path("memes.json")
        try:
            os.makedirs(resolve_path("videos"), exist_ok=True)
        except Exception as e:
            print(f"Не удалось создать папку videos: {e}")

        if not os.path.isfile(config_path):
            for src in (resource_path("config.json"), resource_path("config.example.json")):
                if os.path.isfile(src):
                    try:
                        shutil.copyfile(src, config_path)
                        print(f"Создан {config_path} из встроенного примера.")
                        break
                    except Exception as e:
                        print(f"Не удалось скопировать {src}: {e}")
            if not os.path.isfile(config_path):
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump({}, f, ensure_ascii=False, indent=2)

        if not os.path.isfile(memes_path):
            src = resource_path("memes.json")
            if os.path.isfile(src):
                try:
                    shutil.copyfile(src, memes_path)
                    print(f"Создан {memes_path} из встроенного примера.")
                except Exception as e:
                    print(f"Не удалось скопировать {src}: {e}")

        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
        if not isinstance(self.config, dict):
            self.config = {}
        self.config.setdefault("idle_timeout_sec", 60)
        self.config.setdefault("chat_duration_sec", 2.5)
        self.config.setdefault("skin", "")
        # --- Этап 2: новые поля конфигурации ---
        self.config.setdefault("wake_phrases", [])
        self.config.setdefault("bubble_opacity", 0.94)
        self.config.setdefault("bottom_offset", DEFAULT_BOTTOM_OFFSET)
        self.config.setdefault("character_preset", "derzky")
        self.config.setdefault("voice_volume", 100)
        self.config.setdefault("autostart", False)
        self.config.setdefault("mic_device", None)
        if not isinstance(self.config.get("telegram"), dict):
            self.config["telegram"] = {}
        tg = self.config["telegram"]
        tg.setdefault("enabled", False)
        tg.setdefault("api_id", "")
        tg.setdefault("api_hash", "")
        tg.setdefault("contacts", {})
        if not isinstance(tg.get("contacts"), dict):
            tg["contacts"] = {}
        if not isinstance(self.config.get("steam"), dict):
            self.config["steam"] = {}
        st = self.config["steam"]
        st.setdefault("api_key", "")
        st.setdefault("friends", {})
        if not isinstance(st.get("friends"), dict):
            st["friends"] = {}
        if not isinstance(self.config.get("hotkeys"), dict):
            self.config["hotkeys"] = {}
        self.config["hotkeys"].setdefault("toggle_window", "Ctrl+Alt+M")
        self.config["hotkeys"].setdefault("open_settings", "Ctrl+Alt+S")

        if os.path.isfile(memes_path):
            with open(memes_path, "r", encoding="utf-8") as f:
                self.memes = json.load(f)
        else:
            self.memes = {
                "wake_video": WAKE_VIDEO,
                "fallback_video": FALLBACK_VIDEO,
                "idle_loop_video": "videos/12.mp4",
                "idle_random_videos": [FALLBACK_VIDEO],
                "reactions": [],
            }
        if not isinstance(self.memes, dict):
            self.memes = {}
        self.memes.setdefault("wake_video", WAKE_VIDEO)
        self.memes.setdefault("fallback_video", FALLBACK_VIDEO)
        self.memes.setdefault("idle_loop_video", "videos/12.mp4")
        self.memes.setdefault("idle_random_videos", [self.memes["fallback_video"]])
        if not self.memes.get("idle_random_videos"):
            self.memes["idle_random_videos"] = [self.memes["fallback_video"]]
        self.memes.setdefault("reactions", [])

    def save_config(self):
        with open(resolve_path("config.json"), "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    # ---------- Shimeji: геометрия, физика, состояния ----------

    def _niri_json(self, *args, timeout=1.0):
        """Возвращает JSON от `niri msg -j ...` или None при ошибке."""
        try:
            res = subprocess.run(
                ["niri", "msg", "-j", *args],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
            )
            if res.returncode != 0:
                return None
            return json.loads(res.stdout.decode("utf-8", "replace"))
        except Exception:
            return None

    def _niri_probe(self):
        """Проверяет, что мы работаем под Niri и его IPC доступен."""
        if not shutil.which("niri") or not os.environ.get("WAYLAND_DISPLAY"):
            return False
        outputs = self._niri_json("outputs")
        return isinstance(outputs, dict) and bool(outputs)

    def _niri_action(self, action, *args, timeout=1.0):
        try:
            subprocess.run(
                ["niri", "msg", "action", action, *args],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
            )
        except Exception:
            pass

    def _niri_output_geometry(self):
        """Размер логического экрана из `niri msg -j focused-output`."""
        now = time.monotonic()
        if (self._niri_output_size is not None
                and now - self._niri_output_checked < 2.0):
            return self._niri_output_size

        size = None
        data = self._niri_json("focused-output")
        logical = data.get("logical") if isinstance(data, dict) else None
        if isinstance(logical, dict):
            try:
                w = int(round(float(logical["width"])))
                h = int(round(float(logical["height"])))
                if w > 0 and h > 0:
                    size = (w, h)
            except (KeyError, TypeError, ValueError):
                size = None

        if size is None:
            outputs = self._niri_json("outputs")
            if isinstance(outputs, dict):
                for out in outputs.values():
                    logical = (out or {}).get("logical") or {}
                    try:
                        w = int(round(float(logical["width"])))
                        h = int(round(float(logical["height"])))
                    except (KeyError, TypeError, ValueError):
                        continue
                    if w > 0 and h > 0:
                        size = (w, h)
                        break

        if size is not None and (
            size != self._niri_output_size or not self._niri_output_checked
        ):
            self._niri_output_size = size
            self._niri_output_checked = now
        return self._niri_output_size

    def _query_niri_geom(self, force=False):
        """Находит окно Mellper через `niri msg -j windows` и возвращает (x, y, w, h)."""
        if not self._niri_mode:
            return None
        now = time.monotonic()
        if (not force and self._niri_geom is not None
                and now - self._niri_geom_time < 0.02):
            return self._niri_geom

        def find_window(windows):
            if not isinstance(windows, list):
                return None
            # Сначала ищем по запомненному window_id, чтобы не перепутать окно
            # с другим окном с тем же заголовком.
            if self._niri_id is not None:
                for item in windows:
                    if item.get("id") == self._niri_id:
                        return item
            for item in windows:
                if str(item.get("title") or "") == "Mellper":
                    return item
            return None

        window = find_window(self._niri_json("windows"))
        if window is None:
            self._niri_id = None
            return None

        wid = window.get("id")
        if self._niri_id != wid:
            self._niri_id = wid

        if not window.get("is_floating", False):
            # move-floating-window работает только с плавающими окнами.
            self._niri_action("move-window-to-floating", "--id", str(wid))
            window = find_window(self._niri_json("windows")) or window

        layout = window.get("layout") or {}
        pos = None

        def valid_number(value):
            return (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(float(value))
            )

        for candidate in (
            layout.get("tile_pos_in_workspace_view"),
            layout.get("floating_pos"),
            layout.get("pos_in_workspace_view"),
            window.get("floating_pos"),
            window.get("pos"),
        ):
            if (
                isinstance(candidate, (list, tuple))
                and len(candidate) >= 2
                and valid_number(candidate[0])
                and valid_number(candidate[1])
            ):
                pos = candidate
                break
        size = layout.get("window_size") or window.get("size")
        if pos is None:
            return None
        if not isinstance(size, (list, tuple)) or len(size) < 2:
            size = (self.width(), self.height())
        if not (valid_number(size[0]) and valid_number(size[1])):
            size = (self.width(), self.height())

        geom = (
            float(pos[0]),
            float(pos[1]),
            int(round(float(size[0]))),
            int(round(float(size[1]))),
        )
        self._niri_geom = geom
        self._niri_geom_time = now
        return geom

    def sync_niri_position(self):
        """Синхронизирует локальные pos_x/pos_y с реальным положением окна в Niri.

        Вызывается перед возобновлением физики/ходьбы после перетаскивания.
        Пока пользователь активно тащит окно, запрос к Niri не делаем.
        Жёсткая защита: если в JSON от Niri координаты null/не числа, НИКОГДА
        не затираем self.pos_x/self.pos_y (в частности, нулём) — оставляем
        последнюю валидную позицию.
        """
        if not self._niri_mode:
            return False
        if self.dragging or self._system_moving:
            return False
        self._niri_geom = None
        self._niri_geom_time = 0.0
        raw = self._niri_json("windows")
        window = None
        if isinstance(raw, list):
            if self._niri_id is not None:
                for item in raw:
                    if isinstance(item, dict) and item.get("id") == self._niri_id:
                        window = item
                        break
            if window is None:
                for item in raw:
                    if (
                        isinstance(item, dict)
                        and str(item.get("title") or "") == "Mellper"
                    ):
                        window = item
                        break
        if window is None:
            return False
        self._niri_id = window.get("id", self._niri_id)
        layout = window.get("layout") or {}

        def valid_number(value):
            return (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(float(value))
            )

        pos = None
        for candidate in (
            layout.get("tile_pos_in_workspace_view"),
            layout.get("floating_pos"),
            layout.get("pos_in_workspace_view"),
            window.get("floating_pos"),
            window.get("pos"),
        ):
            if (
                isinstance(candidate, (list, tuple))
                and len(candidate) >= 2
                and valid_number(candidate[0])
                and valid_number(candidate[1])
            ):
                pos = candidate
                break

        if pos is None:
            # Координаты null/отсутствуют — не трогаем локальную позицию.
            return False

        x = float(pos[0])
        y = float(pos[1])
        size = layout.get("window_size") or window.get("size")
        if (
            isinstance(size, (list, tuple))
            and len(size) >= 2
            and valid_number(size[0])
            and valid_number(size[1])
        ):
            w = int(round(float(size[0])))
            h = int(round(float(size[1])))
        else:
            w = int(round(self.width()))
            h = int(round(self.height()))
        self.pos_x = x
        self.pos_y = y
        self._niri_geom = (x, y, w, h)
        self._niri_geom_time = time.monotonic()
        self._pos_synced = True
        return True

    def _window_geometry(self):
        """Текущая геометрия окна: из niri под Niri, иначе из Qt."""
        if self._niri_mode:
            geom = self._query_niri_geom()
            if geom is not None:
                return geom
            if self._pos_synced:
                # Не откатываемся к Qt-координатам (под Wayland это часто 0,0) —
                # используем последнюю известную позицию окна.
                width = float(self._niri_geom[2]) if self._niri_geom else float(self.width())
                height = float(self._niri_geom[3]) if self._niri_geom else float(self.height())
                return (float(self.pos_x), float(self.pos_y), width, height)
        return (
            float(self.x()),
            float(self.y()),
            float(self.width()),
            float(self.height()),
        )

    def _move_window_to(self, x, y):
        """Перемещает окно в абсолютные координаты (через niri под Niri)."""
        x = int(round(x))
        y = int(round(y))
        if self._niri_mode:
            geom = self._query_niri_geom()
            if geom is None or self._niri_id is None:
                return
            gx, gy, gw, gh = geom
            dx = x - int(round(gx))
            dy = y - int(round(gy))
            if dx == 0 and dy == 0:
                return
            self._niri_action(
                "move-floating-window",
                "--id", str(self._niri_id),
                "--x", f"{dx:+d}",
                "--y", f"{dy:+d}",
            )
            # Сразу обновляем локальный кэш, чтобы не отправить тот же сдвиг дважды
            # в рамках одного кадра (до следующего запроса niri msg -j windows).
            self._niri_geom = (float(x), float(y), gw, gh)
            self._niri_geom_time = time.monotonic()
            self.pos_x = float(x)
            self.pos_y = float(y)
            self._pos_synced = True
            return
        self.move(x, y)

    def _screen_bounds(self):
        """(left, top, width, height) монитора в тех же координатах, что и окно."""
        if self._niri_mode:
            size = self._niri_output_geometry()
            if size is not None:
                return (0, 0, size[0], size[1])
        geo = self.screen_geometry()
        return (geo.left(), geo.top(), geo.width(), geo.height())

    def screen_geometry(self):
        screen = QApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = QApplication.primaryScreen()
        return screen.availableGeometry()

    def _bottom_offset(self):
        try:
            value = float(self.config.get("bottom_offset", DEFAULT_BOTTOM_OFFSET))
        except (TypeError, ValueError):
            value = DEFAULT_BOTTOM_OFFSET
        return max(0.0, min(150.0, value))

    def _ground_y(self):
        """Y-координата пола: нижняя граница рабочей области экрана минус отступ."""
        screen = QApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is not None:
            bottom = screen.availableGeometry().bottom()
        else:
            _left, top, _width, height = self._screen_bounds()
            bottom = top + height
        return bottom - self._bottom_offset()

    def _ground_top(self):
        return self._ground_y()

    def _clamp_x(self, x):
        _gx, _gy, width, _gh = self._window_geometry()
        left, _top, screen_w, _screen_h = self._screen_bounds()
        min_x = left
        max_x = max(min_x, left + screen_w - int(width))
        return int(round(max(min_x, min(float(x), float(max_x)))))

    def _anchor_to_bottom(self):
        """Держит окно нижней кромкой на нижней границе экрана (без изменения размера)."""
        if self.is_dragging or not self.on_ground:
            return
        gx, gy, width, height = self._window_geometry()
        left, top, screen_w, _screen_h = self._screen_bounds()
        max_x = max(left, left + screen_w - int(width))
        target_x = int(round(max(left, min(gx, max_x))))
        target_y = int(round(self._ground_y() - height))
        if int(round(gx)) != target_x or int(round(gy)) != target_y:
            self._move_window_to(target_x, target_y)

    def _schedule_next_state(self, first=False):
        now = time.monotonic()
        if first:
            self.next_state_change = now + random.uniform(1.2, 3.0)
        else:
            self.next_state_change = now + random.uniform(5.0, 12.0)

    def _pick_next_walk_state(self):
        choices = [s for s in SHIMEJI_STATES if s != self.walk_state]
        return random.choice(choices)

    def _is_frozen(self):
        # Во время речи/LLM/мема/диалога настроек Мэлл стоит на месте.
        return bool(self.is_playing_reaction or self.agent_busy or self.is_dialog_open)

    def tick(self):
        now = time.monotonic()
        dt = max(0.0, min(now - self._last_tick, 0.1))
        self._last_tick = now
        self.update_shimeji(dt)
        self._refresh_skin_orientation()
        self.next_frame()

    def update_shimeji(self, dt):
        if self.is_dragging:
            return
        wx, wy, ww, wh = self._window_geometry()
        left, top, screen_w, _screen_h = self._screen_bounds()
        ground_top = self._ground_y()
        min_x = left
        max_x = max(min_x, left + screen_w - int(ww))
        frozen = self._is_frozen()

        if not self.on_ground:
            # Полёт после броска: гравитация, отскок от нижней границы, трение о края.
            self.vy += GRAVITY * dt
            nx = wx + self.vx * dt
            ny = wy + self.vy * dt
            if nx < min_x:
                nx = min_x
                self.vx = -self.vx * BOUNCE_RESTITUTION
            elif nx > max_x:
                nx = max_x
                self.vx = -self.vx * BOUNCE_RESTITUTION
            if ny + wh >= ground_top:
                ny = ground_top - wh
                if abs(self.vy) > 160.0:
                    # Лёгкий отскок от нижней границы.
                    self.vy = -self.vy * BOUNCE_RESTITUTION
                    self.vx *= 0.72
                else:
                    self.vy = 0.0
                    self.on_ground = True
                    self.walk_state = "IDLE"
                    self._schedule_next_state(first=True)
                    if abs(self.vx) < 10.0:
                        self.vx = 0.0
            self._move_window_to(nx, ny)
            if self.on_ground:
                self._anchor_to_bottom()
            return

        if frozen:
            if self.walk_state != "IDLE":
                self.walk_state = "IDLE"
            self._anchor_to_bottom()
            return

        # Скольжение по инерции после броска вдоль нижней границы.
        if abs(self.vx) > 10.0:
            nx = wx + self.vx * dt
            if nx < min_x:
                nx = min_x
                self.vx = -self.vx * BOUNCE_RESTITUTION
            elif nx > max_x:
                nx = max_x
                self.vx = -self.vx * BOUNCE_RESTITUTION
            self.vx *= max(0.0, 1.0 - 5.0 * dt)
            if abs(self.vx) < 10.0:
                self.vx = 0.0
            self._move_window_to(nx, ground_top - wh)
            return

        # Спокойный режим: IDLE / WALK_LEFT / WALK_RIGHT (без ползания по стенкам).
        now = time.monotonic()
        if now >= self.next_state_change:
            self.walk_state = self._pick_next_walk_state()
            self._schedule_next_state()
            print(f"[Shimeji] {self.walk_state}")

        if self.walk_state in ("WALK_LEFT", "WALK_RIGHT"):
            try:
                speed = float(self.config.get("walk_speed", DEFAULT_WALK_SPEED))
            except (TypeError, ValueError):
                speed = DEFAULT_WALK_SPEED
            speed = max(0.0, min(speed, 600.0))
            direction = -1.0 if self.walk_state == "WALK_LEFT" else 1.0
            nx = wx + direction * speed * dt
            if nx <= min_x:
                nx = min_x
                self.walk_state = "WALK_RIGHT"
            elif nx >= max_x:
                nx = max_x
                self.walk_state = "WALK_LEFT"
            target_x = int(round(nx))
            target_y = int(round(ground_top - wh))
            self._move_window_to(target_x, target_y)
        else:
            self._anchor_to_bottom()

    # ---------- Скины персонажа ----------

    def active_skin(self):
        skin_id = str(self.config.get("skin") or "")
        return self.skins_by_id.get(skin_id)

    def _skin_target_height(self):
        try:
            scale = float(self.config.get("video_scale", 0.45))
        except (TypeError, ValueError):
            scale = 0.45
        scale = max(0.05, min(scale, 2.0))
        # Любой скин приводится к единой базовой высоте, затем масштабируется video_scale.
        return max(1, int(round(BASE_HEIGHT * scale)))

    def _stop_skin_movie(self):
        movie = self.skin_movie
        self.skin_movie = None
        self._loaded_skin_id = None
        self._skin_scaled_pixmap = QPixmap()
        self._skin_applied_mirror = False
        if movie is not None:
            try:
                movie.frameChanged.disconnect(self._on_skin_frame)
            except Exception:
                pass
            try:
                movie.stop()
            except Exception:
                pass
            movie.deleteLater()

    def _load_skin(self, skin):
        """Загружает выбранный скин: анимированный через QMovie, статичный QPixmap."""
        if skin is None:
            self._stop_skin_movie()
            return False
        skin_id = skin.get("id")
        if self._loaded_skin_id == skin_id:
            if self.skin_movie is not None and self.skin_movie.state() == QMovie.MovieState.Paused:
                self.skin_movie.setPaused(False)
            elif self.skin_movie is not None and self.skin_movie.state() == QMovie.MovieState.NotRunning:
                self.skin_movie.start()
            return True

        self._stop_skin_movie()
        self._loaded_skin_id = skin_id
        skin_type = str(skin.get("type") or "static").lower()
        if skin_type == "animated":
            path = skin_asset_path(skin, "file", "anim.webp")
            movie = QMovie(path)
            if movie.isValid() and movie.frameCount() != 1:
                # CacheNone: длинная анимация не должна занимать гигабайты в RAM.
                movie.setCacheMode(QMovie.CacheMode.CacheNone)
                movie.frameChanged.connect(self._on_skin_frame)
                self.skin_movie = movie
                movie.start()
                self._on_skin_frame(0)
                return True
            movie.deleteLater()

        path = skin_asset_path(skin, "file", "preview.png")
        pix = QPixmap(path)
        if pix.isNull():
            pix = QPixmap(skin_asset_path(skin, "preview", "preview.png"))
        if pix.isNull():
            print(f"[Скин] Не удалось загрузить скин {skin_id}: {path}")
            self._loaded_skin_id = None
            return False
        target_h = self._skin_target_height()
        self._skin_scaled_pixmap = pix.scaledToHeight(
            target_h, Qt.TransformationMode.SmoothTransformation
        )
        self._apply_skin_frame()
        return True

    def _on_skin_frame(self, _frame_no=0):
        if self.skin_movie is None:
            return
        pix = self.skin_movie.currentPixmap()
        if pix.isNull():
            return
        target_h = self._skin_target_height()
        if pix.height() != target_h:
            pix = pix.scaledToHeight(target_h, Qt.TransformationMode.SmoothTransformation)
        self._skin_scaled_pixmap = pix
        self._apply_skin_frame()

    def _apply_skin_frame(self):
        if self.is_playing_reaction or self._skin_scaled_pixmap.isNull():
            return
        mirror = self.walk_state == "WALK_LEFT"
        pix = self._skin_scaled_pixmap
        if mirror:
            pix = pix.transformed(QTransform().scale(-1, 1))
        self.video_label.setPixmap(pix)
        self._skin_applied_mirror = mirror
        self.adjustSize()
        self._anchor_to_bottom()

    def _refresh_skin_orientation(self):
        if self.is_playing_reaction or self._skin_scaled_pixmap.isNull():
            return
        if (self.walk_state == "WALK_LEFT") != self._skin_applied_mirror:
            self._apply_skin_frame()

    def set_skin(self, skin_id):
        skin_id = str(skin_id or "")
        if skin_id and skin_id not in self.skins_by_id:
            print(f"[Скин] Неизвестный скин: {skin_id}")
            return
        self.config["skin"] = skin_id
        self.save_config()
        skin = self.skins_by_id.get(skin_id)
        label = (skin.get("name") if skin else None) or "Классический (видео-мемы)"
        print(f"[Скин] Выбран: {skin_id or 'classic'} — {label}")
        if not self.is_playing_reaction:
            self.start_idle_loop()
            self.show_status_bubble(f"Скин: {label}", 2600)

    def play_greeting(self):
        """Стартовое приветствие при запуске: мем + сообщение в баббле на нижней панели."""
        text = self.greeting_text()
        video = str(self.greeting_video() or "").replace("\\", "/")
        if video and os.path.exists(resolve_path(video)):
            self._greeting_bubble_active = True
            self.start_video(video, text, 0.0)
            print(f"[Приветствие] {video}: {text}")
        else:
            print(f"[Приветствие] видео не найдено: {video}")
            self.show_status_bubble(text, 6000)
            self._schedule_next_state(first=True)

    def remove_chroma_key(self, frame):
        h, w, _ = frame.shape
        frame = frame[:int(h * 0.90), :]

        try:
            scale = float(self.config.get("video_scale", 0.45))
        except (TypeError, ValueError):
            scale = 0.45
        scale = max(0.05, min(scale, 2.0))
        frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_green = np.array([35, 80, 80])
        upper_green = np.array([85, 255, 255])
        mask = cv2.inRange(hsv, lower_green, upper_green)
        mask_inv = cv2.bitwise_not(mask)

        rgba = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
        rgba[:, :, 3] = mask_inv
        return rgba

    def start_idle_loop(self):
        self.is_playing_reaction = False
        self.reaction_max_duration = None
        self.reaction_deadline = None
        self.walk_state = "IDLE"
        self.audio.stop()
        self.bubble.hide()
        if self.cap:
            self.cap.release()
            self.cap = None
        skin = self.active_skin()
        if skin is not None:
            if self._load_skin(skin):
                self._apply_skin_frame()
            else:
                self.cap = cv2.VideoCapture(resolve_path(self.memes["idle_loop_video"]))
        else:
            self._stop_skin_movie()
            self.cap = cv2.VideoCapture(resolve_path(self.memes["idle_loop_video"]))
        self.adjustSize()
        self._anchor_to_bottom()
        # После реакции/сна снова выходим гулять (через пару секунд).
        self._schedule_next_state(first=True)
        if self._greeting_bubble_active:
            self._greeting_bubble_active = False
            # Даём прочитать стартовое приветствие ещё немного после мема.
            self.show_status_bubble(self.greeting_text(), 3500)

    def show_status_bubble(self, text, duration_ms=2500):
        """Короткий статус в облачке (не привязанный к плейбеку мема)."""
        self.bubble.setText(truncate_status(text, 220))
        self.bubble.show()
        self.adjustSize()
        self._anchor_to_bottom()
        self.bubble_timer.stop()
        self.bubble_timer.start(int(duration_ms))

    def _hide_status_bubble(self):
        if not self.is_playing_reaction:
            self.bubble.hide()
            self.adjustSize()
            self._anchor_to_bottom()

    def start_video(self, path, text="", max_duration=None):
        """
        Запуск мема. text — текст облачка.
        max_duration: None — для чата берётся chat_duration_sec (2.5 с),
        0 — полный мем с облачком (статус инструмента), >0 — обрезать видео/звук.
        """
        self.bubble_timer.stop()
        self.is_playing_reaction = True
        self.walk_state = "IDLE"
        self.last_activity = time.time()
        self.reaction_max_duration = None
        self.reaction_deadline = None

        duration = None
        if text:
            if max_duration is None:
                duration = float(self.config.get("chat_duration_sec", 2.5))
            elif float(max_duration) > 0:
                duration = float(max_duration)
            self.bubble.setText(str(text))
            self.bubble.show()
        else:
            self.bubble.hide()

        if duration is not None:
            self.reaction_max_duration = duration
            self.reaction_deadline = time.time() + duration

        if self.skin_movie is not None:
            self.skin_movie.setPaused(True)

        if self.cap:
            self.cap.release()
        full_path = resolve_path(path)
        self.cap = cv2.VideoCapture(full_path)

        # Мгновенный запуск заранее подготовленного WAV через paplay.
        audio_path = _audio_path_for(full_path)
        try:
            self.audio.play(audio_path, max_duration=self.reaction_max_duration)
        except Exception as e:
            print("Ошибка аудио:", e)

        self.next_frame()

    def next_frame(self):
        if not self.cap or not self.cap.isOpened():
            return

        if (self.is_playing_reaction and self.reaction_deadline is not None
                and time.time() >= self.reaction_deadline):
            self.start_idle_loop()
            return

        ret, frame = self.cap.read()
        if not ret:
            if self.is_playing_reaction:
                self.start_idle_loop()
            else:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return

        # Идём влево — зеркалим кадр, чтобы Мэлл смотрел по направлению движения.
        if self.walk_state == "WALK_LEFT":
            frame = cv2.flip(frame, 1)

        rgba = self.remove_chroma_key(frame)
        h, w, ch = rgba.shape
        qimg = QImage(rgba.data, w, h, ch * w, QImage.Format.Format_RGBA8888)
        self.video_label.setPixmap(QPixmap.fromImage(qimg))
        self.adjustSize()
        self._anchor_to_bottom()

    def check_idle(self):
        if self.is_playing_reaction or self.agent_busy or self.is_dialog_open:
            return
        if time.time() - self.last_activity > self.config["idle_timeout_sec"]:
            random_vid = random.choice(self.memes["idle_random_videos"])
            self.start_video(random_vid)

    # ---------- Голос → агент → действие ----------

    def handle_text(self, text):
        """Обработка фразы извне (например, из консоли/тестов) с паузой прогулки."""
        self.agent_busy = True
        try:
            self._handle_text(text)
        finally:
            self.agent_busy = False

    def _handle_text(self, text):
        """Обрабатывает распознанную фразу: будит, вызывает агента, выполняет инструмент или играет мем."""
        wake_file = find_wake_phrase(text, self.config, self.memes)
        if wake_file:
            self.signals.play_meme.emit(wake_file, "", 0.0)
            return

        decision = route_with_llm(text, self.memes, self.config)
        action = decision.get("action", "chat")
        print(f"[Агент]: {decision}")

        if action == "tool":
            tool = decision.get("tool", "")
            args = decision.get("args", {})
            result = execute_tool(tool, args, self.config)
            print(f"[Инструмент] {tool}({args}) -> {result}")
            if result.get("dangerous"):
                # Опасная команда → мем «Нет» и отказ в облачке.
                self.signals.play_meme.emit(
                    self.deny_video(),
                    truncate_status("Нет, братишка! Такое я делать не буду — команда опасная."),
                    0.0,
                )
            elif result.get("ok"):
                # Успешное действие → «Хорошо, братишка!» + короткий статус в облачке.
                if tool == "schedule_telegram_message":
                    # Навык 1: Мэлл сразу отвечает мемом 08.mp4 «Хорошо, братишка!».
                    self.signals.play_meme.emit("videos/08.mp4", "Хорошо, братишка!", 0.0)
                else:
                    status = decision.get("text") or result.get("message") or "Готово, братишка!"
                    self.signals.play_meme.emit(self.agree_video(), truncate_status(status), 0.0)
            else:
                # Безопасная, но не выполненная команда → фоллбэк-мем с причиной.
                reply = f"Не вышло: {result.get('message') or 'что-то пошло не так'}"
                chat_duration = float(self.config.get("chat_duration_sec", 2.5))
                self.signals.play_meme.emit(
                    self.memes.get("fallback_video", FALLBACK_VIDEO),
                    truncate_status(reply),
                    chat_duration,
                )
            return

        if action == "meme":
            file = decision.get("file") or self.memes.get("fallback_video", FALLBACK_VIDEO)
            self.signals.play_meme.emit(file, "", 0.0)
            return

        # action == "chat": болтовня/вопрос → videos/01.mp4 и облачко до 2.5 секунд.
        chat_duration = float(self.config.get("chat_duration_sec", 2.5))
        fallback_file = self.memes.get("fallback_video", FALLBACK_VIDEO)
        reply = decision.get("text") or DEFAULT_CHAT_TEXT
        self.signals.play_meme.emit(fallback_file, reply, chat_duration)

    def voice_worker(self):
        recognizer = sr.Recognizer()

        fs = 16000
        chunk_sec = 3.5

        print("Mellper слушает микрофон...")
        while True:
            if self.is_playing_reaction:
                time.sleep(0.3)
                continue

            mic_device = self.config.get("mic_device")
            try:
                recording = sd.rec(int(chunk_sec * fs), samplerate=fs, channels=1, dtype="int16", device=mic_device)
            except Exception:
                recording = sd.rec(int(chunk_sec * fs), samplerate=fs, channels=1, dtype="int16")
            sd.wait()

            if np.max(np.abs(recording)) < 600:
                continue

            self.last_activity = time.time()
            audio_data = sr.AudioData(recording.tobytes(), fs, 2)

            # Пока распознаём речь и думаем над ответом — Мэлл стоит на месте.
            self.agent_busy = True
            try:
                try:
                    text = recognizer.recognize_google(audio_data, language="ru-RU").lower()
                except Exception:
                    continue

                if not text:
                    continue
                print(f"[Ты]: {text}")
                self._handle_text(text)
            finally:
                self.agent_busy = False

    # ---------- Контекстное меню и настройки ----------

    def set_llm_mode(self, mode):
        mode = LLM_MODE_ALIASES.get(str(mode).strip().lower(), "local")
        self.config["llm_mode"] = mode
        self.save_config()
        print(f"Режим LLM: {mode}")
        if mode == "local":
            label = f"LLM: Local — {self.config.get('local_model') or DEFAULT_LOCAL_MODEL}"
        elif mode == "cloud":
            label = f"LLM: Cloud — {self.config.get('cloud_model') or 'модель не задана'}"
        else:
            label = "LLM: Free (g4f / без ключа)"
        self.show_status_bubble(label)

    def open_llm_settings(self):
        # Единое окно настроек: маскот (Shimeji), приветствие и LLM.
        self.open_settings()

    def change_wake_phrase(self):
        """Быстрое изменение кодовой фразы из контекстного меню."""
        current = str(self.config.get("wake_phrase") or "").strip()
        text, ok = QInputDialog.getText(
            self,
            "MELLPER — Кодовая фраза",
            "Новая кодовая фраза пробуждения:",
            QLineEdit.EchoMode.Normal,
            current,
        )
        if not ok:
            return
        phrase = " ".join(str(text or "").split()).lower()
        if not phrase:
            self.show_status_bubble("Кодовая фраза не может быть пустой.")
            return
        self.config["wake_phrase"] = phrase
        self.save_config()
        print(f"Кодовая фраза: {phrase}")
        self.show_status_bubble(f"Кодовая фраза: «{phrase}»", 3000)

    def show_context_menu(self, global_pos):
        # Защита от двойного открытия: на части платформ ПКМ приходит и как
        # mousePressEvent, и как contextMenuEvent.
        self._context_menu_guard = time.monotonic()

        menu = QMenu(self)
        style_menu(menu)
        add_menu_header(menu, "MELLPER")

        settings_act = QAction("Настройки…", self)
        settings_act.triggered.connect(self.open_settings)
        menu.addAction(settings_act)

        wake_act = QAction("Изменить кодовую фразу…", self)
        wake_act.triggered.connect(self.change_wake_phrase)
        menu.addAction(wake_act)
        menu.addSeparator()

        mode_menu = QMenu("Режим LLM", menu)
        style_menu(mode_menu, checkable=True)
        menu.addMenu(mode_menu)
        mode_group = QActionGroup(self)
        mode_group.setExclusive(True)
        current_mode = resolve_llm_backend(self.config)
        for mode, label in LLM_MODES:
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(mode == current_mode)
            action.triggered.connect(lambda checked=False, m=mode: self.set_llm_mode(m))
            mode_group.addAction(action)
            mode_menu.addAction(action)

        mode_menu.addSeparator()
        llm_settings_act = QAction("Настроить URL и модель…", self)
        llm_settings_act.triggered.connect(self.open_llm_settings)
        mode_menu.addAction(llm_settings_act)

        menu.addSeparator()
        skin_menu = QMenu("Скин персонажа", menu)
        style_menu(skin_menu, checkable=True)
        menu.addMenu(skin_menu)
        skin_group = QActionGroup(self)
        skin_group.setExclusive(True)
        current_skin = str(self.config.get("skin") or "")
        skin_entries = [("", "Классический (видео-мемы)")]
        for skin in self.skins:
            skin_id = skin.get("id") or ""
            name = skin.get("name") or skin_id
            if str(skin.get("type") or "").lower() == "animated":
                name = f"{name}  ·  анимация"
            skin_entries.append((skin_id, name))
        for skin_id, label in skin_entries:
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(skin_id == current_skin)
            action.triggered.connect(lambda checked=False, sid=skin_id: self.set_skin(sid))
            skin_group.addAction(action)
            skin_menu.addAction(action)

        menu.addSeparator()
        quit_act = QAction("Закрыть", self)
        quit_act.triggered.connect(self.quit_app)
        menu.addAction(quit_act)

        menu.exec(global_pos)

    def contextMenuEvent(self, event):
        # Надёжный ПКМ на Wayland/Niri/X11/Windows/macOS: если меню уже
        # открыто из mousePressEvent, не открываем его повторно.
        if time.monotonic() - self._context_menu_guard < 0.35:
            event.accept()
            return
        self.show_context_menu(event.globalPos())
        event.accept()

    # ---------- Перетаскивание мышкой + бросок ----------

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Пауза Shimeji и сброс скоростей на время перетаскивания.
            self.dragging = True
            self.on_ground = False
            self.vx = 0.0
            self.vy = 0.0
            self.walk_state = "IDLE"
            gp = event.globalPosition().toPoint()
            self.drag_offset = gp - self.frameGeometry().topLeft()
            self.drag_last_pos = gp
            self.drag_samples = [(time.monotonic(), gp)]
            self._system_moving = False
            if self._niri_mode and self._niri_id is None:
                self._query_niri_geom(force=True)
            # На Linux/Wayland (Niri) НЕ вызываем startSystemMove: композитор
            # перехватывает мышь и mouseReleaseEvent не приходит. Таскаем вручную.
            if not self._manual_wayland_drag:
                handle = self.windowHandle()
                if handle is not None:
                    try:
                        self._system_moving = bool(handle.startSystemMove())
                    except Exception as e:
                        print(f"startSystemMove недоступен: {e}")
                        self._system_moving = False
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            event.accept()
            self.show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        # Если композитор сам тащит окно (startSystemMove), mouseMove не нужен.
        if self.dragging and not self._system_moving:
            curr = event.globalPosition().toPoint()
            last = self.drag_last_pos if self.drag_last_pos is not None else curr
            dx = curr.x() - last.x()
            dy = curr.y() - last.y()
            if dx != 0 or dy != 0:
                self.pos_x += dx
                self.pos_y += dy
                # Импульс для броска после отпускания.
                self.vx = dx * 0.5
                self.vy = dy * 0.5
                if self._niri_mode:
                    if self._niri_id is None:
                        self._query_niri_geom(force=True)
                    if self._niri_id is not None:
                        self._niri_action(
                            "move-floating-window",
                            "--id", str(self._niri_id),
                            "--x", f"{dx:+d}",
                            "--y", f"{dy:+d}",
                        )
                        if self._niri_geom is not None:
                            gw = self._niri_geom[2]
                            gh = self._niri_geom[3]
                        else:
                            gw = int(round(self.width()))
                            gh = int(round(self.height()))
                        self._niri_geom = (
                            float(self.pos_x), float(self.pos_y), gw, gh
                        )
                        self._niri_geom_time = time.monotonic()
                else:
                    self.move(self.x() + dx, self.y() + dy)
                self.drag_last_pos = curr
                now = time.monotonic()
                self.drag_samples.append((now, curr))
                if len(self.drag_samples) > 8:
                    self.drag_samples.pop(0)
            event.accept()

    def _reset_drag_state(self):
        self._system_moving = False
        self.drag_offset = None
        self.drag_last_pos = None
        self.drag_samples = []
        self.on_ground = False
        self.walk_state = "IDLE"
        self._last_tick = time.monotonic()

    def _finish_drag(self):
        """Завершает перетаскивание: синхронизация геометрии Niri."""
        if not self.dragging:
            return
        self.dragging = False
        # Niri: разовая синхронизация реальных координат окна через
        # `niri msg -j windows`; при null-координатах sync_niri_position()
        # оставляет последнюю валидную позицию (не затирает нулём).
        if self._niri_mode:
            self.sync_niri_position()
        self._reset_drag_state()

    def _check_drag_release(self):
        if not (self.dragging and self._system_moving):
            return
        if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            self._finish_drag()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.dragging:
            self.dragging = False
            if self._niri_mode:
                self.sync_niri_position()
            self._reset_drag_state()
            event.accept()

    def open_settings(self):
        self.is_dialog_open = True
        self.walk_state = "IDLE"
        accepted = False
        values = None
        try:
            dialog = LLMSettingsDialog(self.config, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                accepted = True
                values = dialog.values()
        finally:
            self.is_dialog_open = False
            self._last_tick = time.monotonic()
            self._schedule_next_state(first=True)
        if accepted and values:
            old_skin = str(self.config.get("skin") or "")
            old_scale = self.config.get("video_scale")
            old_autostart = bool(self.config.get("autostart", False))
            self.config.update(values)
            self.save_config()
            mode = resolve_llm_backend(self.config)
            print(
                f"Настройки сохранены: walk_speed={self.config.get('walk_speed')}, "
                f"video_scale={self.config.get('video_scale')}, "
                f"bubble_opacity={self.config.get('bubble_opacity')}, "
                f"skin={self.config.get('skin') or 'classic'}, "
                f"greeting_video={self.config.get('greeting_video')}, "
                f"safe_mode={self.config.get('safe_mode')}, "
                f"llm_mode={self.config.get('llm_mode')}, "
                f"preset={self.config.get('character_preset')}"
            )
            # Применяем новые настройки к живым компонентам.
            self.audio.set_volume(self.config.get("voice_volume", 100))
            self.bubble.set_opacity(self.config.get("bubble_opacity", 0.94))
            if bool(self.config.get("autostart", False)) != old_autostart:
                ok_auto, msg_auto = apply_autostart(bool(self.config.get("autostart", False)))
                if not ok_auto:
                    print(f"[Автозапуск] {msg_auto}")
            # Подхватываем импортированные в диалоге скины.
            self.skins = list_skins()
            self.skins_by_id = {s["id"]: s for s in self.skins}
            # Перезапускаем Telegram-клиент и горячие клавиши под новый конфиг.
            try:
                if self.telegram_service.is_enabled():
                    self.telegram_service.reload()
                else:
                    self.telegram_service.stop()
            except Exception as e:
                print(f"[Telegram] Не удалось перезапустить сервис: {e}")
            try:
                self._start_hotkeys()
            except Exception as e:
                print(f"[Горячие клавиши] {e}")
            skin_changed = (
                str(self.config.get("skin") or "") != old_skin
                or self.config.get("video_scale") != old_scale
            )
            if skin_changed:
                self._stop_skin_movie()
                if not self.is_playing_reaction:
                    self.start_idle_loop()
            self.show_status_bubble(
                "Настройки сохранены. "
                f"Режим LLM: {LLM_MODE_LABELS.get(mode, mode)}"
            )


def main():
    """Точка входа Mellper.

    Создаёт пустые videos/ и skins/ рядом с приложением, если медиапака нет,
    чтобы программа запускалась и не падала молча без видео/скинов.
    """
    for folder in ("videos", "skins"):
        try:
            os.makedirs(os.path.join(BASE_DIR, folder), exist_ok=True)
        except Exception as e:
            print(f"[Старт] Не удалось создать папку {folder}/: {e}")

    # Сканируем установленные приложения при старте (.desktop / .lnk / .app),
    # чтобы open_app умел запускать любую программу без правок словаря.
    refresh_installed_apps()
    app = QApplication(sys.argv)
    app.setWindowIcon(make_tray_icon())
    window = MellOverlay()
    window.show()
    return app.exec()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        traceback.print_exc()
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(
                None,
                "Mellper — ошибка запуска",
                f"Не удалось запустить Mellper:\n\n{type(e).__name__}: {e}\n\n"
                "Проверьте, что рядом с приложением есть папки videos/ и skins/ "
                "и установлены все зависимости.",
            )
        except Exception:
            print(f"Критическая ошибка Mellper: {e}")
        sys.exit(1)



