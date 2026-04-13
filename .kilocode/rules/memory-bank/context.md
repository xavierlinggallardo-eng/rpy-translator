# Active Context: RPY Translator

## Current State

**Project Status**: ✅ Complete

RPY Translator - A tool for translating Ren'Py game files with GUI.

## Recently Completed

- [x] RPY parser module for extracting translatable strings
- [x] Translation memory module for caching translations
- [x] Translation engines module with token preservation (Mock, LibreTranslate, Argos)
- [x] Reinserter module for applying translations back to RPY files
- [x] Config manager module for settings persistence
- [x] Translator core orchestrator
- [x] GUI with Tkinter
- [x] Main entry point
- [x] Build files (requirements.txt, build.spec, build.sh)
- [x] All tests passing

## Project Structure

| File | Purpose | Status |
|------|---------|--------|
| `src/rpy_parser.py` | Parse RPY files | ✅ |
| `src/translation_memory.py` | Cache translations | ✅ |
| `src/translation_engines.py` | Translation engines | ✅ |
| `src/reinserter.py` | Reinsert translations | ✅ |
| `src/config_manager.py` | Settings management | ✅ |
| `src/translator_core.py` | Main orchestrator | ✅ |
| `src/gui.py` | Tkinter GUI | ✅ |
| `src/main.py` | Entry point | ✅ |
| `src/build.spec` | PyInstaller spec | ✅ |
| `src/build.sh` | Build script | ✅ |
| `src/requirements.txt` | Dependencies | ✅ |

## Features

- Parse Ren'Py RPY files and extract translatable strings
- Multiple translation engines (Mock, LibreTranslate, Argos)
- Token preservation: [variables], {b}, {color}, __dunder__
- Translation memory cache
- GUI with Tkinter
- Export to JSON, CSV, TMX formats

## How to Run

```bash
cd src
python3 main.py
```

## How to Build Executable

```bash
cd src
pip install -r requirements.txt
pyinstaller build.spec --clean
```

The executable will be in `dist/rpy_translator`

## Session History

| Date | Changes |
|------|---------|
| 2026-04-13 | Created complete RPY Translator project |
