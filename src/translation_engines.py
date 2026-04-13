__all__ = ["TranslationEngine", "LibreTranslateEngine", "ArgosTranslateEngine", 
           "MockTranslateEngine", "TokenPreservingTranslator"]


import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, List, Tuple


class TranslationEngine(ABC):
    """Abstract base class for translation engines."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of the translation engine."""
        pass
    
    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate text from source language to target language."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the translation engine is available."""
        pass
    
    def get_languages(self) -> List[str]:
        """Get list of supported languages."""
        return ["en", "es", "fr", "de", "it", "pt", "ru", "ja", "zh", "ko"]


class MockTranslateEngine(TranslationEngine):
    """Mock translation engine for testing."""
    
    def __init__(self):
        self._available = True
    
    @property
    def name(self) -> str:
        return "Mock Translator"
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Mock translation - reverses text for testing."""
        if target_lang == "es":
            return self._mock_spanish(text)
        elif target_lang == "fr":
            return self._mock_french(text)
        elif target_lang == "de":
            return self._mock_german(text)
        return f"[{target_lang}] {text}"
    
    def _mock_spanish(self, text: str) -> str:
        """Mock Spanish translations for testing."""
        replacements = {
            "Hello": "Hola",
            "World": "Mundo",
            "Player": "Jugador",
            "Start": "Iniciar",
            "Continue": "Continuar",
            "Save": "Guardar",
            "Load": "Cargar",
            "Settings": "Configuración",
            "Exit": "Salir",
            "Welcome": "Bienvenido",
            "Press": "Presiona",
            "Enter": "Entrar",
            "to": "para",
            "the": "el",
            "game": "juego",
            "Are you sure?": "¿Estás seguro?",
            "Yes": "Sí",
            "No": "No",
        }
        
        result = text
        for eng, esp in replacements.items():
            result = result.replace(eng, esp)
        
        if result == text:
            result = f"[ES] {text}"
        
        return result
    
    def _mock_french(self, text: str) -> str:
        return f"[FR] {text}"
    
    def _mock_german(self, text: str) -> str:
        return f"[DE] {text}"
    
    def is_available(self) -> bool:
        return self._available


class LibreTranslateEngine(TranslationEngine):
    """LibreTranslate API integration."""
    
    def __init__(self, api_url: str = "http://localhost:5000"):
        self.api_url = api_url.rstrip('/')
        self._available = None
    
    @property
    def name(self) -> str:
        return "LibreTranslate"
    
    def is_available(self) -> bool:
        if self._available is not None:
            return self._available
        
        try:
            import requests
            resp = requests.get(f"{self.api_url}/languages", timeout=5)
            self._available = resp.status_code == 200
        except Exception:
            self._available = False
        
        return self._available
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate using LibreTranslate API."""
        import requests
        
        try:
            resp = requests.post(
                f"{self.api_url}/translate",
                json={
                    "q": text,
                    "source": source_lang,
                    "target": target_lang,
                    "format": "text"
                },
                timeout=30
            )
            resp.raise_for_status()
            return resp.json().get("translatedText", text)
        except Exception as e:
            raise Exception(f"LibreTranslate error: {e}")
    
    def get_languages(self) -> List[str]:
        """Get available languages from LibreTranslate."""
        try:
            import requests
            resp = requests.get(f"{self.api_url}/languages", timeout=10)
            if resp.status_code == 200:
                langs = resp.json()
                return [lang.get("code", lang.get("language", "")) for lang in langs]
        except Exception:
            pass
        return super().get_languages()


class ArgosTranslateEngine(TranslationEngine):
    """Argos Translate (offline) integration."""
    
    def __init__(self):
        self._available = None
        self._languages = None
    
    @property
    def name(self) -> str:
        return "Argos Translate"
    
    def is_available(self) -> bool:
        if self._available is not None:
            return self._available
        
        try:
            import argos_translate.package
            import argos_translate.translate
            self._available = True
        except ImportError:
            self._available = False
        
        return self._available
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate using Argos Translate."""
        if not self.is_available():
            raise Exception("Argos Translate not available")
        
        try:
            import argos_translate.translate
            import argos_translate.package
            
            # Install language packages if needed
            self._ensure_language_installed(source_lang, target_lang)
            
            # Perform translation
            translatedText = argos_translate.translate.translate(text, source_lang, target_lang)
            return str(translatedText)
        except Exception as e:
            raise Exception(f"Argos Translate error: {e}")
    
    def _ensure_language_installed(self, source: str, target: str) -> None:
        """Ensure language packages are installed."""
        try:
            import argos_translate.package
            import argos_translate.translate
            
            # Get available packages
            available_packages = argos_translate.package.get_available_packages()
            
            # Find and install source language
            source_pkg = None
            target_pkg = None
            for pkg in available_packages:
                if pkg.from_code == source and pkg.to_code == target:
                    target_pkg = pkg
                    source_pkg = pkg
                    break
            
            if target_pkg and not target_pkg.is_installed():
                target_pkg.install()
        except Exception:
            pass
    
    def get_languages(self) -> List[str]:
        """Get available languages from Argos Translate."""
        try:
            import argos_translate.package
            packages = argos_translate.package.get_available_packages()
            langs = set()
            for pkg in packages:
                langs.add(pkg.from_code)
                langs.add(pkg.to_code)
            return sorted(list(langs))
        except Exception:
            return super().get_languages()


class TokenPreservingTranslator:
    """
    Wrapper that preserves special tokens during translation.
    
    Tokens preserved:
    - Variable markers: [variable_name], {variable}
    - RPG markers: {color=...}, {b}, {i}, {font=...}
    - Dunder variables: __variable__
    - Custom tokens: {custom_tag}
    """
    
    def __init__(self, engine: TranslationEngine):
        self.engine = engine
    
    @property
    def name(self) -> str:
        return self.engine.name
    
    def is_available(self) -> bool:
        return self.engine.is_available()
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate while preserving tokens."""
        # Extract and replace special tokens
        tokens = self._extract_tokens(text)
        
        # Process dunder variables first (before creating placeholders)
        text = self._process_dunders(text)
        
        # Create placeholders for remaining tokens
        placeholder_map = {}
        for i, token in enumerate(tokens):
            placeholder = f"__RPTOK{i}__"
            placeholder_map[placeholder] = token
            text = text.replace(token, placeholder, 1)
        
        # Translate the text with placeholders
        translated = self.engine.translate(text, source_lang, target_lang)
        
        # Restore tokens from placeholders
        for placeholder, token in placeholder_map.items():
            translated = translated.replace(placeholder, token)
        
        # Restore dunder variables
        translated = self._restore_dunders(translated)
        
        return translated
    
    def _extract_tokens(self, text: str) -> List[str]:
        """Extract special tokens from text."""
        tokens = []
        
        # Variable patterns
        patterns = [
            r'\{[a-zA-Z_][a-zA-Z0-9_]*[^}]*\}',  # {variable}, {color=#ff0000}
            r'\[[a-zA-Z_][a-zA-Z0-9_]*\]',       # [variable]
            r'\{\{',                              # Escaped braces {{
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            tokens.extend(matches)
        
        return tokens
    
    def _process_dunders(self, text: str) -> str:
        """Process __dunder__ variables."""
        # Replace __variable__ with a placeholder we can restore later
        return re.sub(r'__([a-zA-Z_][a-zA-Z0-9_]*?)__', r'__DUNDER__\1__', text)
    
    def _restore_dunders(self, text: str) -> str:
        """Restore __dunder__ variables."""
        return re.sub(r'__DUNDER__([a-zA-Z_][a-zA-Z0-9_]*?)__', r'__\1__', text)
    
    def get_languages(self) -> List[str]:
        """Get available languages."""
        return self.engine.get_languages()


def get_engine(engine_type: str, **kwargs) -> TranslationEngine:
    """Factory function to get a translation engine."""
    engines = {
        "mock": MockTranslateEngine,
        "libre": LibreTranslateEngine,
        "argos": ArgosTranslateEngine,
    }
    
    engine_class = engines.get(engine_type.lower())
    if not engine_class:
        raise ValueError(f"Unknown engine type: {engine_type}")
    
    return engine_class(**kwargs)


def get_all_engines() -> Dict[str, TranslationEngine]:
    """Get all available translation engines."""
    engines = {
        "mock": MockTranslateEngine(),
        "libre": LibreTranslateEngine(),
        "argos": ArgosTranslateEngine(),
    }
    
    # Filter to only available engines
    available = {}
    for name, engine in engines.items():
        if engine.is_available():
            available[name] = engine
    
    return available
