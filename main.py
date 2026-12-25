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

import numpy as np
import cv2
import sounddevice as sd
import speech_recognition as sr

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QMenu, QInputDialog,
    QDialog, QFormLayout, QLineEdit, QComboBox, QDialogButtonBox, QSystemTrayIcon,
    QDoubleSpinBox, QCheckBox, QPushButton, QFrame, QScrollArea, QWidgetAction,
    QSizePolicy,
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QObject, QRectF, QEvent, QSize, QPoint,
    QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup,
)
from PyQt6.QtGui import (
    QImage, QPixmap, QAction, QActionGroup, QIcon, QPainter, QColor, QPen, QFont,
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
"""

BUBBLE_QSS = """
QFrame#speechBubble {
    background-color: rgba(30, 30, 46, 240);
    border: 1.5px solid #89b4fa;
    border-radius: 16px;
}
QLabel#bubbleBadge {
    background-color: rgba(203, 166, 247, 40);
    color: #cba6f7;
    border: none;
    border-radius: 8px;
    padding: 2px 9px;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.6px;
}
QLabel#bubbleText {
    background: transparent;
    border: none;
    color: #cdd6f4;
    font-family: 'Inter', 'Noto Sans', 'DejaVu Sans', sans-serif;
    font-size: 13px;
    font-weight: 500;
}
"""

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

    def _player_command(self, wav_path):
        """Команда системного проигрывателя WAV для текущей ОС."""
        if sys.platform == "darwin":
            return ["afplay", wav_path]
        for name in ("paplay", "pw-play", "aplay"):
            player = shutil.which(name)
            if player:
                return [player, wav_path]
        ffplay = shutil.which("ffplay")
        if ffplay:
            return [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", wav_path]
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


def build_agent_system_prompt(memes):
    catalog = build_meme_catalog(memes)
    fallback_file = memes.get("fallback_video") or FALLBACK_VIDEO
    return (
        "Ты — Мэлл, дерзкий, саркастичный и самоуверенный голосовой ИИ-агент, который живёт на рабочем столе компьютера. "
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
        "Если это URL/домен — откроется сайт, иначе — поиск по запросу.\n\n"

        "ФОРМАТ ОТВЕТА — СТРОГО ОДИН JSON-ОБЪЕКТ без markdown, без пояснений и без текста вокруг:\n"
        '{"action":"tool","tool":"open_app","args":{"name":"steam"},"say":"Открываю Steam, братишка!"}\n'
        '{"action":"tool","tool":"run_command","args":{"cmd":"wpctl set-volume @DEFAULT_AUDIO_SINK@ 10%+"},"say":"Делаю громче!"}\n'
        '{"action":"tool","tool":"open_url","args":{"query_or_url":"погода в Москве"},"say":"Гляну погоду."}\n'
        '{"action":"meme","file":"videos/XX.mp4","say":""}\n'
        '{"action":"chat","file":"' + fallback_file + '","text":"дерзкий ответ в стиле Мэлла"}\n\n'

        "ЖЁСТКИЕ ПРАВИЛА ВЫБОРА action (соблюдай строго):\n"
        "1. ПО УМОЛЧАНИЮ ВСЕГДА выбирай \"action\": \"chat\" с \"file\": \"" + fallback_file + "\" и \"text\": "
        "дерзким, живым, саркастичным ответом в стиле Мэлла именно на реплику пользователя (1–2 предложения, на русском).\n"
        "2. На ЛЮБЫЕ вопросы («как дела», «что делаешь», «как ты», «что как дела», «почему», «зачем», «что это»), "
        "рассуждения, болтовню и реплики без ярко выраженной эмоции отвечай ТОЛЬКО \"action\": \"chat\". "
        "Отвечать мемом на вопросы ЗАПРЕЩЕНО.\n"
        "3. \"action\": \"meme\" выбирай ТОЛЬКО если реплика пользователя на 100% совпадает с конкретной эмоцией "
        "из словаря ниже — это чистая эмоциональная реакция без вопроса и без просьбы. Примеры точных соответствий: "
        "явная похвала за сделанную работу / «молодец» / «работает» -> 02.mp4; приветствие -> 25.mp4; "
        "прощание -> 26.mp4; желание спать / «спокойной ночи» -> 27.mp4; смех -> 10.mp4; страх -> 11.mp4; "
        "злость/наезд -> 15.mp4; отказ «нет» -> 05.mp4; пофигизм -> 06.mp4. "
        "Если есть хоть малейшее сомнение или фраза не является чистой эмоцией — выбирай \"chat\".\n"
        "4. Просьба выполнить задачу (открыть приложение/сайт, создать файл, узнать погоду, изменить громкость и т.п.) -> "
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
        {"role": "system", "content": build_agent_system_prompt(memes)},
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


class LLMSettingsDialog(QDialog):
    """Стильное окно настроек (Catppuccin Mocha): маскот, приветствие и LLM."""

    def __init__(self, config, parent=None):
        super().__init__(parent)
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
        self.resize(640, 720)
        self.setMinimumWidth(600)
        self._drag_offset = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        panel = QFrame(self)
        panel.setObjectName("panel")
        outer.addWidget(panel)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(26, 22, 26, 22)
        panel_layout.setSpacing(14)

        # ----- Шапка: прыгающий маскот, название и кнопка закрытия -----
        header = QWidget(panel)
        header.setObjectName("headerBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(13)

        mascot_pixmap = load_mascot_pixmap(56)
        header_draggable = [header]
        if mascot_pixmap.isNull():
            # Файла assets/mascot.png нет — оставляем резервный бейдж "M".
            logo = QLabel("M", header)
            logo.setObjectName("logoBadge")
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            header_layout.addWidget(logo, 0, Qt.AlignmentFlag.AlignVCenter)
            header_draggable.append(logo)
        else:
            self.mascot_container = QWidget(header)
            self.mascot_container.setObjectName("mascotContainer")
            self.mascot_container.setFixedHeight(68)
            mascot_width = max(44, mascot_pixmap.width() + 12)
            self.mascot_container.setFixedWidth(mascot_width)

            self.mascot_label = QLabel(self.mascot_container)
            self.mascot_label.setObjectName("mascotLabel")
            self.mascot_label.setPixmap(mascot_pixmap)
            self.mascot_label.setFixedSize(mascot_pixmap.width(), mascot_pixmap.height())
            self.mascot_label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
            )
            rest_x = (mascot_width - mascot_pixmap.width()) // 2
            # 3 px запаса снизу, чтобы маскот «стоял» на нижней границе контейнера.
            rest_y = 68 - mascot_pixmap.height() - 3
            self.mascot_label.move(rest_x, rest_y)

            # Плавный зацикленный прыжок: вверх — OutQuad (замедление к вершине),
            # вниз — InQuad (ускорение к земле).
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

            header_layout.addWidget(
                self.mascot_container, 0, Qt.AlignmentFlag.AlignVCenter
            )
            header_draggable.extend(
                [self.mascot_container, self.mascot_label]
            )

        title_box = QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(1)
        title = QLabel("MELLPER", header)
        title.setObjectName("titleLabel")
        subtitle = QLabel("Настройки ассистента", header)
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

        # ----- Прокручиваемая область настроек -----
        scroll = QScrollArea(panel)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        content = QWidget()
        content.setObjectName("content")
        scroll.setWidget(content)
        panel_layout.addWidget(scroll, 1)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 4, 10, 4)
        content_layout.setSpacing(14)

        def add_card(text):
            """Карточка-группа настроек (#181825) со скруглением и заголовком."""
            card = QFrame(content)
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 15, 18, 18)
            card_layout.setSpacing(11)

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

        def add_hint(parent_layout, text, parent):
            label = QLabel(text, parent)
            label.setObjectName("hintLabel")
            label.setWordWrap(True)
            parent_layout.addWidget(label)

        def make_form():
            form = QFormLayout()
            form.setContentsMargins(0, 0, 0, 0)
            form.setHorizontalSpacing(16)
            form.setVerticalSpacing(10)
            form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            return form

        def add_row(form, parent, label_text, field):
            label = QLabel(label_text, parent)
            label.setObjectName("fieldLabel")
            form.addRow(label, field)

        def add_group(form, parent, text):
            label = QLabel(text, parent)
            label.setObjectName("groupLabel")
            form.addRow(label)

        # ===================== Карточка 1: маскот (Shimeji) =====================
        card_mascot, card_mascot_layout = add_card("МАСКОТ · SHIMEJI")
        mascot_form = make_form()

        self.wake_phrase_edit = QLineEdit(str(config.get("wake_phrase") or "мелстрой"), card_mascot)
        self.wake_phrase_edit.setPlaceholderText("мелстрой")
        add_row(mascot_form, card_mascot, "Кодовая фраза:", self.wake_phrase_edit)

        self.walk_speed_spin = QDoubleSpinBox(card_mascot)
        self.walk_speed_spin.setRange(5.0, 400.0)
        self.walk_speed_spin.setDecimals(0)
        self.walk_speed_spin.setSingleStep(5.0)
        self.walk_speed_spin.setSuffix(" px/с")
        self.walk_speed_spin.setValue(float(config.get("walk_speed") or DEFAULT_WALK_SPEED))
        self.walk_speed_spin.setToolTip("Скорость прогулки вдоль нижней границы экрана")
        add_row(mascot_form, card_mascot, "Скорость ходьбы:", self.walk_speed_spin)

        self.video_scale_spin = QDoubleSpinBox(card_mascot)
        self.video_scale_spin.setRange(0.10, 1.00)
        self.video_scale_spin.setDecimals(2)
        self.video_scale_spin.setSingleStep(0.05)
        self.video_scale_spin.setValue(float(config.get("video_scale") or 0.45))
        self.video_scale_spin.setToolTip("Масштаб персонажа (размер окна маскота)")
        add_row(mascot_form, card_mascot, "Масштаб персонажа:", self.video_scale_spin)

        self.safe_mode_check = QCheckBox("Безопасный режим (запретить shell-команды run_command)", card_mascot)
        self.safe_mode_check.setChecked(bool(config.get("safe_mode", False)))
        self.safe_mode_check.setToolTip(
            "Включено: Мэлл выполняет только open_app и open_url, а run_command блокируется.\n"
            "Выключено: разрешены безопасные bash-команды (опасные по-прежнему запрещены)."
        )
        mascot_form.addRow(self.safe_mode_check)

        card_mascot_layout.addLayout(mascot_form)

        # ===================== Карточка 2: приветствие ==========================
        card_greeting, card_greeting_layout = add_card("СТАРТОВОЕ ПРИВЕТСТВИЕ")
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
        add_hint(
            card_greeting_layout,
            "Проигрывается один раз при запуске: Мэлл появляется на нижней панели и машет бабблом.",
            card_greeting,
        )

        # ===================== Карточка 3: LLM ==================================
        card_llm, card_llm_layout = add_card("ИНТЕЛЛЕКТ · LLM")
        add_hint(
            card_llm_layout,
            "Единый OpenAI-совместимый формат запросов.\n"
            "• Local — Ollama / llama.cpp / LM Studio (например http://localhost:11434/v1, модель qwen3).\n"
            "• Cloud — любой OpenAI-совместимый API по ключу (OpenAI, OpenRouter, Groq и др.).\n"
            "• Free — бесплатно без ключа через g4f (а если g4f не установлен — резервный free_url).",
            card_llm,
        )

        form = make_form()

        self.mode_combo = QComboBox(card_llm)
        for mode, label in LLM_MODES:
            self.mode_combo.addItem(label, mode)
        idx = self.mode_combo.findData(resolve_llm_backend(config))
        self.mode_combo.setCurrentIndex(idx if idx >= 0 else 0)
        add_row(form, card_llm, "Режим LLM:", self.mode_combo)

        add_group(form, card_llm, "LOCAL · ЛОКАЛЬНАЯ МОДЕЛЬ")
        self.local_url_edit = QLineEdit(str(config.get("local_url") or DEFAULT_LOCAL_URL), card_llm)
        self.local_url_edit.setPlaceholderText(DEFAULT_LOCAL_URL)
        self.local_model_edit = QLineEdit(str(config.get("local_model") or DEFAULT_LOCAL_MODEL), card_llm)
        self.local_model_edit.setPlaceholderText(DEFAULT_LOCAL_MODEL)
        add_row(form, card_llm, "Local URL:", self.local_url_edit)
        add_row(form, card_llm, "Local модель:", self.local_model_edit)

        add_group(form, card_llm, "CLOUD · ОБЛАЧНЫЙ API")
        self.cloud_url_edit = QLineEdit(str(config.get("cloud_url") or DEFAULT_CLOUD_URL), card_llm)
        self.cloud_url_edit.setPlaceholderText("https://api.openai.com/v1 или https://openrouter.ai/api/v1")
        self.cloud_model_edit = QLineEdit(str(config.get("cloud_model") or DEFAULT_CLOUD_MODEL), card_llm)
        self.cloud_model_edit.setPlaceholderText("gpt-4o-mini / openai/gpt-4o-mini / llama-3.3-70b-versatile")
        self.cloud_key_edit = QLineEdit(str(config.get("cloud_api_key") or ""), card_llm)
        self.cloud_key_edit.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.cloud_key_edit.setPlaceholderText("sk-... (хранится в config.json)")
        add_row(form, card_llm, "Cloud URL:", self.cloud_url_edit)
        add_row(form, card_llm, "Cloud модель:", self.cloud_model_edit)
        add_row(form, card_llm, "Cloud API-ключ:", self.cloud_key_edit)

        add_group(form, card_llm, "FREE · БЕЗ КЛЮЧА (G4F)")
        self.free_url_edit = QLineEdit(str(config.get("free_url") or DEFAULT_FREE_URL), card_llm)
        self.free_url_edit.setPlaceholderText(DEFAULT_FREE_URL)
        self.free_model_edit = QLineEdit(str(config.get("free_model") or DEFAULT_FREE_MODEL), card_llm)
        self.free_model_edit.setPlaceholderText(DEFAULT_FREE_MODEL)
        add_row(form, card_llm, "Free URL (резерв):", self.free_url_edit)
        add_row(form, card_llm, "Free модель (g4f):", self.free_model_edit)

        card_llm_layout.addLayout(form)

        self.note_label = QLabel("", card_llm)
        self.note_label.setObjectName("noteLabel")
        self.note_label.setWordWrap(True)
        card_llm_layout.addWidget(self.note_label)
        content_layout.addStretch(1)

        # ----- Кнопки -----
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

        self.mode_combo.currentIndexChanged.connect(self._update_note)
        self.local_url_edit.textChanged.connect(self._update_note)
        self.local_model_edit.textChanged.connect(self._update_note)
        self.cloud_url_edit.textChanged.connect(self._update_note)
        self.cloud_model_edit.textChanged.connect(self._update_note)
        self.free_url_edit.textChanged.connect(self._update_note)
        self.free_model_edit.textChanged.connect(self._update_note)
        self._update_note()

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
        return {
            "wake_phrase": self.wake_phrase_edit.text().strip() or "мелстрой",
            "walk_speed": float(self.walk_speed_spin.value()),
            "video_scale": round(float(self.video_scale_spin.value()), 2),
            "greeting_video": self.greeting_combo.currentData() or DEFAULT_GREETING_VIDEO,
            "greeting_text": self.greeting_text_edit.text().strip() or DEFAULT_GREETING_TEXT,
            "safe_mode": bool(self.safe_mode_check.isChecked()),
            "llm_mode": self.mode_combo.currentData() or "local",
            "local_url": self.local_url_edit.text().strip() or DEFAULT_LOCAL_URL,
            "local_model": self.local_model_edit.text().strip() or DEFAULT_LOCAL_MODEL,
            "cloud_url": self.cloud_url_edit.text().strip(),
            "cloud_model": self.cloud_model_edit.text().strip(),
            "cloud_api_key": self.cloud_key_edit.text().strip(),
            "free_url": self.free_url_edit.text().strip() or DEFAULT_FREE_URL,
            "free_model": self.free_model_edit.text().strip() or DEFAULT_FREE_MODEL,
        }


class BrainSignals(QObject):
    # (путь к видео, текст облачка, максимальная длительность в секундах; 0 = полный мем)
    play_meme = pyqtSignal(str, str, float)


class MellOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.load_configs()
        self.audio = AudioEngine()
        self.signals = BrainSignals()
        self.signals.play_meme.connect(self.start_video)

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
            if getattr(self, "tray_icon", None) is not None:
                self.tray_icon.hide()
        except Exception:
            pass
        QApplication.quit()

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

    def _ground_top(self):
        _left, top, _width, height = self._screen_bounds()
        return top + height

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
        left, top, screen_w, screen_h = self._screen_bounds()
        max_x = max(left, left + screen_w - int(width))
        target_x = int(round(max(left, min(gx, max_x))))
        target_y = int(round(top + screen_h - height))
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
        self.next_frame()

    def update_shimeji(self, dt):
        if self.is_dragging:
            return
        wx, wy, ww, wh = self._window_geometry()
        left, top, screen_w, screen_h = self._screen_bounds()
        ground_top = top + screen_h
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
            self.config.update(values)
            self.save_config()
            mode = resolve_llm_backend(self.config)
            print(
                f"Настройки сохранены: walk_speed={self.config.get('walk_speed')}, "
                f"video_scale={self.config.get('video_scale')}, "
                f"greeting_video={self.config.get('greeting_video')}, "
                f"safe_mode={self.config.get('safe_mode')}, "
                f"llm_mode={self.config.get('llm_mode')}"
            )
            self.show_status_bubble(
                "Настройки сохранены. "
                f"Режим LLM: {LLM_MODE_LABELS.get(mode, mode)}"
            )


if __name__ == "__main__":
    # Сканируем установленные приложения при старте (.desktop / .lnk / .app),
    # чтобы open_app умел запускать любую программу без правок словаря.
    refresh_installed_apps()
    app = QApplication(sys.argv)
    app.setWindowIcon(make_tray_icon())
    window = MellOverlay()
    window.show()
    sys.exit(app.exec())



