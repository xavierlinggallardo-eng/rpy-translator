__all__ = ["ConfigManager", "load_config", "save_config"]


import json
import os
from dataclasses import dataclass, asdict, field
from typing import Optional, Dict, List


@dataclass
class Config:
    """Configuration settings for the translator."""
    # Translation settings
    source_lang: str = "en"
    target_lang: str = "es"
    engine: str = "mock"
    
    # API settings
    libre_translate_url: str = "http://localhost:5000"
    
    # File settings
    translation_memory_file: str = "translation_memory.json"
    output_directory: str = "translations"
    
    # UI settings
    window_width: int = 1200
    window_height: int = 800
    font_size: int = 12
    
    # Advanced settings
    preserve_tokens: bool = True
    use_cache: bool = True
    auto_save_interval: int = 300  # seconds
    
    # Recent files
    recent_files: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """Convert config to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "Config":
        """Create config from dictionary."""
        # Filter to only valid keys
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


class ConfigManager:
    """Manages configuration loading and saving."""
    
    DEFAULT_CONFIG_FILE = "rpy_translator_config.json"
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or self.DEFAULT_CONFIG_FILE
        self.config = self._load()
    
    def _get_default_config_path(self) -> str:
        """Get the default config file path."""
        if os.name == 'nt':  # Windows
            config_dir = os.path.expanduser("~\\AppData\\Local\\RpyTranslator")
        else:  # Unix-like
            config_dir = os.path.expanduser("~/.config/rpy_translator")
        
        os.makedirs(config_dir, exist_ok=True)
        return os.path.join(config_dir, self.DEFAULT_CONFIG_FILE)
    
    def _load(self) -> Config:
        """Load configuration from file."""
        # Try config file path first
        config_path = self.config_file
        
        # If it's not an absolute path, check default locations
        if not os.path.isabs(config_path):
            config_path = self._get_default_config_path()
        
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return Config.from_dict(data)
            except (json.JSONDecodeError, TypeError, KeyError):
                pass
        
        return Config()
    
    def save(self, config_file: Optional[str] = None) -> None:
        """Save configuration to file."""
        config_path = config_file or self.config_file
        
        if not os.path.isabs(config_path):
            config_path = self._get_default_config_path()
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(self.config.to_dict(), f, indent=2)
    
    def get(self) -> Config:
        """Get the current configuration."""
        return self.config
    
    def update(self, **kwargs) -> None:
        """Update configuration values."""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
    
    def add_recent_file(self, filepath: str) -> None:
        """Add a file to the recent files list."""
        if filepath in self.config.recent_files:
            self.config.recent_files.remove(filepath)
        
        self.config.recent_files.insert(0, filepath)
        
        # Keep only last 10 files
        self.config.recent_files = self.config.recent_files[:10]
    
    def get_recent_files(self) -> List[str]:
        """Get the list of recent files."""
        return self.config.recent_files


def load_config(filepath: Optional[str] = None) -> ConfigManager:
    """Load configuration from a file."""
    return ConfigManager(filepath)


def save_config(config_manager: ConfigManager, filepath: Optional[str] = None) -> None:
    """Save configuration to a file."""
    config_manager.save(filepath)
