<div align="center">

<img width="2027" height="1080" alt="banner" src="https://github.com/user-attachments/assets/b06c047b-6764-4a95-b277-f4ff4b9d3c7b" />

# Mellper

**Голосовой десктоп-маскот с мемами, Shimeji-физикой и ИИ-агентом, который реально управляет компьютером.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52?logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20%7C%20macOS-89b4fa)](#установка)
[![Release](https://img.shields.io/badge/release-v*%20→%20Actions-cba6f7)](.github/workflows/release.yml)
[![LLM](https://img.shields.io/badge/LLM-Ollama%20%7C%20DeepSeek%20%7C%20OpenAI-f38ba8)](README.md#llm-ollama--deepseek--free)

</div>

---

## ✨ Что умеет

- 🎙️ **Голосовое управление** — слушает микрофон, распознаёт русскую речь (Google Speech Recognition) и будит Мэлла кодовой фразой (по умолчанию «мелстрой»).
- 🧠 **ИИ-агент с инструментами** — `open_app`, `open_url`, `run_command`. Поддерживает нативный Tool Calling и JSON-режим для любых OpenAI-совместимых моделей.
- 🚀 **Умный запуск любых приложений** — сканирует установленные программы и находит нужную по нечёткому совпадению имени или транслиту:
  - **Linux** — `.desktop` из `/usr/share/applications`, `~/.local/share/applications`, `/var/lib/flatpak/exports/share/applications` (и других XDG-папок). Парсит `Name`, `GenericName`, `Exec`, чистит field-коды `%u %U %f %F %i %c %k` и запускает `Terminal=true` приложения в терминале (`xdg-terminal-exec` → `alacritty -e` → `kitty` → …).
  - **Windows** — ярлыки `.lnk` из меню «Пуск» (пользовательского и общего).
  - **macOS** — приложения `.app` из `/Applications` и `~/Applications`.
  - Примеры: `«опенкод» → OpenCode`, `«обс» → OBS Studio`, `«телега» → Telegram`, `«дискорд» → Discord`.
- 🎭 **30 мемов-реакций** — приветствие, прощание, сон, похвала, отказ, злость и т.д. `memes.json` сопоставляет эмоции и триггеры с видео.
- 🕺 **Shimeji-режим** — маскот ходит по нижней границе экрана, реагирует на бездействие, его можно таскать мышкой и бросать с физикой гравитации и отскока.
- 🪟 **Прозрачное окно** — chroma-key по зелёному фону видео, без рамки, всегда поверх окон, с облачком диалога и треем.
- ⚙️ **Стильные настройки** (Catppuccin Mocha) — кодовая фраза, скорость ходьбы, масштаб, безопасный режим, приветствие и параметры LLM.
- 🛡️ **Безопасность команд** — `run_command` блокирует деструктивные действия (`rm -rf`, `sudo`, `mkfs`, `dd`, выключение, `curl | sh`, форматирование дисков и т.п.); есть безопасный режим, запрещающий shell целиком.
- 🖥️ **Кроссплатформенность** — звук через `paplay` (Linux), `winsound` (Windows), `afplay` (macOS); ссылки — `webbrowser.open()`; готовность к сборке через **PyInstaller** (разделение `sys._MEIPASS` и папки исполняемого файла).

---

## 📦 Установка

### Готовые сборки (Windows / macOS)

1. Откройте [Releases](../../releases).
2. Скачайте `Mellper.exe` (Windows) или `Mellper.dmg` (macOS).
3. **Windows:** запустите `Mellper.exe`. При первом запуске рядом с ним появятся `config.json`, `memes.json` и папка `videos/`.
4. **macOS:** откройте DMG, перетащите `Mellper.app` в `Applications`.

   Сборка не подписана сертификатом Apple, поэтому при первом запуске может понадобиться:
   ```bash
   xattr -dr com.apple.quarantine /Applications/Mellper.app
   ```
   Настройки и видео на macOS хранятся в `Mellper.app/Contents/MacOS/` (рядом с исполняемым файлом).

> ℹ️ В release-сборку не входят видео-мемы (`videos/*.mp4`, `videos/*.mp3`) — положите их в папку `videos/` рядом с `Mellper.exe` (или в `Contents/MacOS` для macOS). Подробнее — в разделе [Видео и мемы](#-видео-и-мемы).

### Linux (из исходников)

```bash
git clone https://github.com/<ваш-ник>/Mellper.git
cd Mellper

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Системные зависимости (пример для Arch / CachyOS):

```bash
sudo pacman -S python ffmpeg libpulse pulseaudio-utils xdg-utils \
  xdg-terminal-exec alacritty   # или kitty / foot / gnome-terminal
```

Для Debian / Ubuntu:

```bash
sudo apt install python3 python3-venv python3-pip ffmpeg pulseaudio-utils \
  xdg-utils xdg-terminal-exec alacritty
```

Запуск:

```bash
python main.py
```

При первом запуске создайте локальную конфигурацию из шаблона (в git она не попадает):

```bash
cp config.example.json config.json
```

> `soundfile` из `requirements.txt` содержит libsndfile с поддержкой MP3 и используется для быстрого декодирования. Если его нет, Mellper автоматически декодирует аудио через `ffmpeg` — убедитесь, что он установлен и доступен в `PATH`.

---

## 🎬 Видео и мемы

В репозитории намеренно **не хранятся** тяжёлые видео и аудио (`videos/*.mp4`, `videos/*.mp3`, `raw_videos/` — в `.gitignore`). Остаются только `videos/.gitkeep`, карта мемов `memes.json` и маскот `assets/mascot.png`.

Чтобы Мэлл ожил, положите в папку `videos/` файлы `01.mp4` … `30.mp4` и соответствующие `01.mp3` … `30.mp3` (зелёный фон для chroma-key, аудио — отдельная дорожка `.mp3`). Смысл каждого файла и триггеры описаны в `memes.json` и `MEME_DESCRIPTIONS` в `main.py`.

Папка `videos/` в рабочей копии выглядит так:

```text
videos/
├── .gitkeep
├── 01.mp4 / 01.mp3   # фоллбэк-чат «бэм-бэм-бэм»
├── 02.mp4 / 02.mp3   # похвала / успех
├── ...
└── 30.mp4 / 30.mp3   # «ты придурочный»
```

Свои реакции можно переназначить в `memes.json`: ключи `wake_video`, `fallback_video`, `idle_loop_video`, `idle_random_videos` и список `reactions` с массивом `triggers`.

---

## 🧠 LLM: Ollama / DeepSeek / Free

Mellper общается с моделями через единый OpenAI-совместимый формат (`/chat/completions`). Режим и параметры меняются в окне настроек (правый клик по маскоту → «Настройки») или в `config.json`.

### Вариант 1. Ollama (локально, без интернета)

```bash
# установите Ollama: https://ollama.com/download
ollama serve
ollama pull qwen3:8b        # или qwen3-16k, llama3.1 и т.п.
```

В настройках Mellper:

| Поле | Значение |
|------|----------|
| Режим LLM | `Local (Ollama / OpenAI-совместимый)` |
| Local URL | `http://localhost:11434/v1` |
| Local модель | `qwen3:8b` |
| Local API-ключ | не нужен |

В `config.json`:

```json
{
  "llm_mode": "local",
  "local_url": "http://localhost:11434/v1",
  "local_model": "qwen3:8b"
}
```

### Вариант 2. DeepSeek API (облако)

Получите ключ в [platform.deepseek.com](https://platform.deepseek.com/api_keys).

| Поле | Значение |
|------|----------|
| Режим LLM | `Cloud (OpenAI-совместимый API)` |
| Cloud URL | `https://api.deepseek.com/v1` |
| Cloud модель | `deepseek-chat` (или `deepseek-reasoner`) |
| Cloud API-ключ | `sk-...` |

В `config.json`:

```json
{
  "llm_mode": "cloud",
  "cloud_url": "https://api.deepseek.com/v1",
  "cloud_model": "deepseek-chat",
  "cloud_api_key": "sk-ваш-ключ"
}
```

> 🔐 `config.json` добавлен в `.gitignore` и **не попадёт в git**. Никогда не коммитьте настоящий API-ключ — для публикации используйте `config.example.json` с пустым ключом.

Тот же режим работает с OpenAI (`https://api.openai.com/v1`, `gpt-4o-mini`), OpenRouter (`https://openrouter.ai/api/v1`), Groq и любым другим OpenAI-совместимым API.

### Вариант 3. Free (без ключа)

Режим `Free` использует `g4f` (если установлен: `pip install g4f`), а при его недоступности — резервный endpoint из `free_url` (по умолчанию `https://text.pollinations.ai/openai`). Ключ не нужен, качество и доступность зависят от стороннего сервиса.

### Остальные параметры

| Параметр | Назначение |
|----------|------------|
| `wake_phrase` | кодовая фраза пробуждения (по умолчанию `мелстрой`); можно задать список `wake_phrases` |
| `wake_phrases` | дополнительные фразы-активаторы (необязательно) |
| `walk_speed` | скорость прогулки по экрану, px/с |
| `bottom_offset` | отступ маскота от низа рабочей области экрана (над доком), px (0–150, по умолчанию 48) |
| `video_scale` | масштаб маскота (0.05–2.0) |
| `idle_timeout_sec` | бездействие до случайного мема, сек |
| `chat_duration_sec` | длительность реплики чата (видео обрезается), сек |
| `greeting_video` / `greeting_text` | стартовое приветствие |
| `agree_video` / `deny_video` | мемы согласия и отказа для действий агента |
| `safe_mode` | `true` — полностью запрещает `run_command` (остаются `open_app` и `open_url`) |
| `search_url` | шаблон поиска для `open_url`, `{query}` подставляется автоматически |

---

## 🖥️ Настройка композиторов (Wayland)

Mellper — прозрачное окно без рамки, всегда поверх остальных. Под Wayland обычный `move()` не двигает окно, поэтому для **Niri** используется IPC (`niri msg`), а под **Hyprland** рекомендуется XWayland-бэкенд Qt.

### Niri

Mellper сам определяет Niri (`WAYLAND_DISPLAY` + `niri` в `PATH`), переводит своё окно во floating-режим и двигает его через `niri msg action move-floating-window` / `move-window-to-floating`.

Добавьте в `~/.config/niri/config.kdl`:

```kdl
window-rule {
    match title="Mellper"
    open-floating true
    draw-border false
    draw-shadow false
    focus-ring { off; }
}

spawn-at-startup "sh" "-c" "cd ~/Mellper && .venv/bin/python main.py"
```

При необходимости поправьте путь к проекту и интерпретатору. Окно Мэлла можно перетаскивать мышкой и бросать — физика и координаты синхронизируются с Niri.

### Hyprland

Для корректного перемещения окна запускайте Mellper с XWayland-платформой Qt:

```ini
# ~/.config/hypr/hyprland.conf

exec-once = sh -c 'cd ~/Mellper && QT_QPA_PLATFORM=xcb .venv/bin/python main.py'

windowrulev2 = float, title:^(Mellper)$
windowrulev2 = pin, title:^(Mellper)$
windowrulev2 = noblur, title:^(Mellper)$
windowrulev2 = noshadow, title:^(Mellper)$
windowrulev2 = noanim, title:^(Mellper)$
windowrulev2 = opacity 1.0 override, title:^(Mellper)$
```

> 💡 Если под Hyprland запустить без `QT_QPA_PLATFORM=xcb`, окно появится, но не сможет перемещаться по рабочему столу нативными средствами Wayland. `xcb` решает эту проблему.

### Другие окружения (X11, KDE, GNOME)

На X11 и в сессиях с XWayland (`QT_QPA_PLATFORM=xcb`) всё работает «из коробки»: позиционирование и перетаскивание идут через Qt. Для Wayland-композиторов без поддержки IPC движения (GNOME/KDE) также поможет `QT_QPA_PLATFORM=xcb`.

---

## 🚀 Умный запуск приложений

Инструмент `open_app(name)` умеет запускать **любую установленную программу** — не только те, что перечислены в словаре.

**Как это работает:**

1. Точное совпадение с алиасами из `APP_CATALOG` / `DIRECT_APPS` (`браузер`, `терминал`, `стим`, `хром`, `вс код`, …) — запуск первого найденного кандидата из `PATH` или Flatpak.
2. Нечёткий поиск по установленным приложениям:
   - **Linux:** парсятся `.desktop`-файлы из `~/.local/share/applications`, `~/.local/share/flatpak/exports/share/applications`, `/var/lib/flatpak/exports/share/applications`, `/usr/share/applications`, `/usr/local/share/applications` и `XDG_DATA_DIRS`;
   - **Windows:** `.lnk`-ярлыки из `%APPDATA%\Microsoft\Windows\Start Menu\Programs` и `%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs`;
   - **macOS:** `.app`-бандлы из `/Applications` и `~/Applications`.
3. Запрос и названия сравниваются в оригинале и в транслите (`опенкод` → `openkod` ≈ `opencode`), по словам и целиком, с порогом похожести.
4. Запасной вариант — запуск команды из `PATH` (например, `htop`).

**Примеры:**

| Голосовая команда | Что запустится |
|-------------------|----------------|
| «Открой опенкод» | OpenCode (`.desktop` → `foot opencode`) |
| «Запусти обс» | OBS Studio |
| «Открой телегу» | Telegram |
| «Открой дискорд» | Discord |
| «Включи файлы» | Файловый менеджер (Nautilus / Dolphin / …) |
| «Открой ютуб» | `open_url` → браузер по умолчанию |

**Особенности парсинга `.desktop`:**

- `Exec` разбирается с учётом кавычек и аргументов; field-коды `%u %U %f %F %i %c %k` (и устаревшие `%d %D %n %N %v %m`) вырезаются, `%%` превращается в `%`, префикс `env VAR=…` отбрасывается;
- `Terminal=true` запускает команду в первом доступном терминале: `xdg-terminal-exec`, `alacritty -e`, `kitty`, `foot`, `wezterm start --`, `kgx --`, `gnome-terminal --`, `konsole -e`, `xfce4-terminal -x`, `x-terminal-emulator -e`, `xterm -e`;
- `Hidden=true` и `NoDisplay=true` пропускаются, `TryExec` проверяется на доступность;
- пользовательские `.desktop` переопределяют системные с тем же именем; учитываются русские и английские локализованные `Name[ru]` / `GenericName[ru]`.

---

## 🛠️ Сборка и релизы (GitHub Actions)

Репозиторий содержит workflow [`.github/workflows/release.yml`](.github/workflows/release.yml): при пуше тега `v*` он автоматически:

1. Собирает `Mellper.exe` на `windows-latest` (`PyInstaller --onefile --windowed`);
2. Собирает `Mellper.app` и упаковывает в `Mellper.dmg` на `macos-latest`;
3. Прикрепляет оба файла к GitHub Release с автоматическими release notes.

Чтобы выпустить релиз:

```bash
git tag v1.0.0
git push origin v1.0.0
```

Через несколько минут в разделе **Releases** появятся `Mellper.exe` и `Mellper.dmg`.

**Что важно знать о сборке:**

- `assets/mascot.png`, `memes.json` и `config.example.json` вшиваются в бинарник (`--add-data`) и читаются из `sys._MEIPASS`;
- `config.json`, `memes.json` и `videos/` создаются/читаются **рядом с исполняемым файлом** (`os.path.dirname(sys.executable)`), а `assets/mascot.png` — из встроенных ресурсов (`sys._MEIPASS`);
- для сборки используются `pyinstaller`, `pillow` (иконка `.ico` для Windows) и `--collect-all soundfile`, чтобы libsndfile попал в дистрибутив.

Локальная сборка:

```bash
pip install pyinstaller pillow
# Linux / macOS
pyinstaller --noconfirm --clean --windowed --name Mellper \
  --add-data "assets:assets" --add-data "memes.json:." --add-data "config.example.json:." \
  --collect-all soundfile main.py

# Windows (PowerShell, разделитель в --add-data — точка с запятой)
pyinstaller --noconfirm --clean --onefile --windowed --name Mellper `
  --add-data "assets;assets" --add-data "memes.json;." --add-data "config.example.json;." `
  --collect-all soundfile main.py
```

---

## 🗂️ Структура проекта

```text
Mellper/
├── main.py                     # приложение: UI, голос, агент, инструменты, сканер приложений
├── memes.json                  # карта мемов: эмоции → видео и триггеры
├── config.example.json         # шаблон настроек (без ключей)
├── config.json                 # ваши настройки и API-ключи (в .gitignore)
├── requirements.txt
├── assets/
│   ├── banner.png              # баннер для README (macOS Sequoia/Tahoe, Liquid Glass)
│   └── mascot.png              # маскот (вшивается в сборку)
├── videos/
│   ├── .gitkeep
│   └── 01.mp4/01.mp3 …         # ваши мемы (в .gitignore)
├── raw_videos/                 # исходники для нарезки (в .gitignore)
├── .github/workflows/release.yml
└── README.md
```

---

## 🩹 Решение проблем

| Проблема | Решение |
|----------|---------|
| Нет видео/мемов, Мэлл молчит | Проверьте, что в `videos/` лежат `XX.mp4` и `XX.mp3`, а `memes.json` ссылается на существующие файлы. |
| Нет звука в Linux | Установите `pulseaudio-utils` (`paplay`) или `pipewire-pulse` / `pw-play`. Mellper сам попробует `paplay` → `pw-play` → `aplay` → `ffplay`. |
| Не распознаётся речь | Нужны микрофон и доступ в интернет (Google Speech Recognition). Проверьте `sounddevice` и права на микрофон. |
| Приложение не находится | Убедитесь, что у него есть `.desktop`-файл (Linux) / ярлык в меню «Пуск» (Windows) / `.app` (macOS) либо команда доступна в `PATH`. Попробуйте произнести название ближе к оригиналу. |
| `Terminal=true` приложение не открывается | Установите любой терминал из списка (`xdg-terminal-exec`, `alacritty`, `kitty`, `foot`, …). |
| Окно не двигается под Wayland | Niri поддерживается через IPC; для Hyprland и других композиторов запускайте с `QT_QPA_PLATFORM=xcb`. |
| `Mellper.app` не открывается на macOS | Выполните `xattr -dr com.apple.quarantine /Applications/Mellper.app`. |
| Нужны права на запись настроек | В PyInstaller-сборке `config.json` и `videos/` должны лежать в папке, доступной для записи (рядом с exe / внутри `Contents/MacOS`). |
| Cloud-режим отвечает ошибкой | Проверьте `cloud_url` (для DeepSeek — `https://api.deepseek.com/v1`), `cloud_model` (`deepseek-chat`) и `cloud_api_key`. |

---

## ❤️ Support the Project / Поддержать разработку

If OWP Metro Shell is useful to you, you can support its development.
Если проект вам полезен — вы можете поддержать разработку.

### 🇷🇺 ЮMoney / СБП

> Переведите любую сумму по ссылке или через СБП по номеру телефона.

- **ЮMoney:** [`yoomoney`](https://yoomoney.ru/to/4100119662863791)
- **СБП:** `+7 (921) 272-51-06`

<div align="center">
<sub>Сделано с ❤️ и Catppuccin Mocha · Hydrogenium</sub>
</div>
