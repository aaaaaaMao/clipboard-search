# AGENTS.md

## Quickstart

```bash
pip install -r requirements.txt
python main.py                  # run the app
```

## Dev commands

> **Important:** Tests must be run from the virtual environment:
>
> ```bash
> venv\Scripts\python.exe -m pytest tests/
> ```

```bash
pytest tests/                   # run all tests (skips Anki integration by default)
pytest tests/ -m anki_integration  # run Anki-integration tests only (needs Anki running)

./build.ps1                     # PyInstaller single-file .exe build
```

There is **no lint, typecheck, or formatter** configured in this repo.

## Tech stack

- **Python 3.13** (dev; `requirements.txt` says >= 3.10.4)
- **PyQt5** GUI, **PyInstaller** packaging
- **pytest + pytest-qt** (4 tests, integration-style — see below)
- **peewee** ORM on SQLite (favorites)
- **fugashi + unidic-lite** for Japanese tokenization
- **mdict-query-r** for local MDict dictionaries
- **pynput** (global mouse hook), **keyboard** (global hotkey), **pywin32** (clipboard)
- **DeepSeek** via `openai` library for AI translation

## Architecture

Entrypoint: `main.py` → `src/app.py` (bootstrap) → `src/ui/windows/main_window.py` (central orchestrator).

### Layer-based structure

```
src/
├── app.py               # Bootstrap: init logging, services, DB
├── core/                # Infrastructure: config, context, logging, constants, service registry
├── clients/             # External data sources: anki_connect, hujiang, ai_translation
├── services/            # Business logic: search_service, clipboard
├── workers/             # QThread subclasses: mouse_monitor, translation, audio_fetch
├── nlp/                 # Japanese tokenization: fugashi_tagger
├── parsers/             # Format conversion: mdict_parser
├── models/              # Data persistence: jp_word (ORM), repository (CRUD)
├── ui/                  # All UI components
│   ├── windows/         # QMainWindow
│   ├── dialogs/         # QDialog
│   └── widgets/         # Reusable QWidget
└── shared/              # Pure utilities: text, kana
```

### Singleton services (`src/core/services.py`)

`config_manager`, `ctx`, and `anki_client` are initialized by `app.bootstrap()` and stored as module-level variables. Other modules import them via:

```python
from src.core.services import config_manager, ctx, anki_client
```

### Config loading (`src/core/config.py`)

1. Load `configs/config.default.json`
2. Merge `configs/config.local.json` on top (`dict.update()`) — this file is **gitignored** and holds API keys.
3. Dot-notation access: `config_manager.get('main_window.width')`

### Search pipeline (`src/services/search_service.py`)

`SearchService` uses `ThreadPoolExecutor(max_workers=3)` to query Anki, MDict, and HuJiang in parallel. MDict init (`init_mdict_querier()`) runs via `asyncio.run()` in the constructor — synchronous blocking.

### Mouse monitoring (`src/workers/mouse_monitor.py`)

`MouseMonitorWorker` is a **QThread** that starts a `pynput.mouse.Listener` in `run()`, blocking via `listener.join()`. It also registers a global `keyboard` Alt hotkey. Signals cross the thread boundary via Qt signals.

## Test prerequisites

Tests in `tests/test_anki_connect_client.py` are **integration tests** that call the real AnkiConnect HTTP API. Anki must be running locally with the AnkiConnect add-on listening on `localhost:8765`.

These tests are marked `anki_integration` and are **skipped by default** (`pytest.ini`). Run them explicitly with `pytest tests/ -m anki_integration`.

## External data

- **MDict dictionaries** (`.mdx`, `.db`, `.css`) belong in `resources/dictionaries/` — **gitignored**.
- **Favorites database** at `data/favorites.db` — auto-created by peewee on first import, **gitignored**.
- **AI API keys** go in `configs/config.local.json` — **gitignored**.

## Windows-only

The app uses `pywin32` for clipboard access and `pynput` for global mouse hooks. It will not run on macOS or Linux.
