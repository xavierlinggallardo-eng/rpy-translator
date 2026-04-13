__all__ = ["TranslationMemory", "load_tm", "save_tm"]


import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, Optional


@dataclass
class TranslationEntry:
    """A single translation memory entry."""
    source: str
    target: str
    source_lang: str = "en"
    target_lang: str = "es"
    context: str = ""
    created_at: str = ""


class TranslationMemory:
    """Translation memory for storing and retrieving past translations."""
    
    def __init__(self, filepath: Optional[str] = None):
        self.filepath = filepath
        self.entries: Dict[str, TranslationEntry] = {}
        if filepath and os.path.exists(filepath):
            self.load()
    
    def add(self, source: str, target: str, source_lang: str = "en", 
            target_lang: str = "es", context: str = "") -> None:
        """Add a translation to the memory."""
        key = source_lang + target_lang + source
        self.entries[key] = TranslationEntry(
            source=source,
            target=target,
            source_lang=source_lang,
            target_lang=target_lang,
            context=context,
            created_at=str(int(os.path.getmtime(self.filepath))) if self.filepath else ""
        )
    
    def lookup(self, source: str, source_lang: str = "en", 
               target_lang: str = "es") -> Optional[str]:
        """Look up a translation by source text."""
        key = source_lang + target_lang + source
        entry = self.entries.get(key)
        return entry.target if entry else None
    
    def get_all(self, source_lang: str = "en", target_lang: str = "es") -> list:
        """Get all entries for a language pair."""
        return [
            asdict(e) for e in self.entries.values()
            if e.source_lang == source_lang and e.target_lang == target_lang
        ]
    
    def save(self, filepath: Optional[str] = None) -> None:
        """Save the translation memory to a file."""
        filepath = filepath or self.filepath
        if not filepath:
            return
        
        data = [asdict(e) for e in self.entries.values()]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load(self, filepath: Optional[str] = None) -> None:
        """Load translation memory from a file."""
        filepath = filepath or self.filepath
        if not filepath or not os.path.exists(filepath):
            return
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.entries = {}
            for item in data:
                entry = TranslationEntry(**item)
                key = entry.source_lang + entry.target_lang + entry.source
                self.entries[key] = entry
        except (json.JSONDecodeError, KeyError):
            self.entries = {}


def load_tm(filepath: str) -> TranslationMemory:
    """Load translation memory from a file."""
    return TranslationMemory(filepath)


def save_tm(tm: TranslationMemory, filepath: str) -> None:
    """Save translation memory to a file."""
    tm.save(filepath)
