"""RPY Translator - A tool for translating Ren'Py game files."""

from rpy_parser import parse_rpy_file, extract_translatable_strings, Segment
from translation_memory import TranslationMemory, load_tm, save_tm
from translation_engines import (
    TranslationEngine,
    MockTranslateEngine,
    LibreTranslateEngine,
    ArgosTranslateEngine,
    TokenPreservingTranslator,
    get_engine,
    get_all_engines
)
from reinserter import Reinserter, reinsert_translations
from config_manager import ConfigManager, Config, load_config, save_config
from translator_core import TranslatorCore, TranslationProgress, create_translator
from gui import TranslatorGUI, run_gui

__version__ = "1.0.0"
__all__ = [
    # Parser
    "parse_rpy_file",
    "extract_translatable_strings",
    "Segment",
    # Translation Memory
    "TranslationMemory",
    "load_tm",
    "save_tm",
    # Translation Engines
    "TranslationEngine",
    "MockTranslateEngine",
    "LibreTranslateEngine",
    "ArgosTranslateEngine",
    "TokenPreservingTranslator",
    "get_engine",
    "get_all_engines",
    # Reinserter
    "Reinserter",
    "reinsert_translations",
    # Config
    "ConfigManager",
    "Config",
    "load_config",
    "save_config",
    # Core
    "TranslatorCore",
    "TranslationProgress",
    "create_translator",
    # GUI
    "TranslatorGUI",
    "run_gui",
]
