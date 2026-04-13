__all__ = ["TranslatorCore", "TranslationProgress", "create_translator"]


import os
import re
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Callable, Tuple

from rpy_parser import parse_rpy_file, Segment
from translation_memory import TranslationMemory
from translation_engines import TranslationEngine, TokenPreservingTranslator
from reinserter import Reinserter
from config_manager import Config


@dataclass
class TranslationProgress:
    """Tracks translation progress."""
    total_segments: int = 0
    translated_segments: int = 0
    current_segment: Optional[str] = None
    errors: list = field(default_factory=list)
    
    def get_percentage(self) -> float:
        if self.total_segments == 0:
            return 0.0
        return (self.translated_segments / self.total_segments) * 100


class TranslatorCore:
    """Central orchestrator for the translation pipeline."""
    
    def __init__(self, engine: TranslationEngine, config: Optional[Config] = None):
        self.engine = engine
        self.config = config or Config()
        self.segments: List[Segment] = []
        self.translations: Dict[str, str] = {}
        self.translation_memory: Optional[TranslationMemory] = None
        self.progress = TranslationProgress()
        
        # Wrap engine with token preservation
        self.translator = TokenPreservingTranslator(engine)
        
        # Load translation memory if available
        tm_file = self.config.translation_memory_file
        if os.path.exists(tm_file):
            self.translation_memory = TranslationMemory(tm_file)
        else:
            self.translation_memory = TranslationMemory()
    
    def load_file(self, filepath: str) -> int:
        """Load and parse an RPY file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
        
        self.segments = parse_rpy_file(filepath)
        self.progress.total_segments = len(self.segments)
        
        return len(self.segments)
    
    def translate_all(self, 
                     progress_callback: Optional[Callable[[TranslationProgress], None]] = None,
                     cancel_check: Optional[Callable[[], bool]] = None) -> Dict[str, str]:
        """Translate all loaded segments."""
        self.translations = {}
        self.progress.translated_segments = 0
        self.progress.errors = []
        
        source_lang = self.config.source_lang
        target_lang = self.config.target_lang
        
        for segment in self.segments:
            # Check for cancellation
            if cancel_check and cancel_check():
                break
            
            self.progress.current_segment = segment.id
            
            # Extract text to translate
            text = self._extract_text(segment)
            if not text:
                continue
            
            # Try translation memory first
            translated_text = None
            if self.config.use_cache and self.translation_memory:
                translated_text = self.translation_memory.lookup(
                    text, source_lang, target_lang
                )
            
            # Translate if not in memory
            if translated_text is None:
                try:
                    translated_text = self.translator.translate(
                        text, source_lang, target_lang
                    )
                    
                    # Save to translation memory
                    if self.translation_memory:
                        self.translation_memory.add(
                            text, translated_text, source_lang, target_lang
                        )
                except Exception as e:
                    self.progress.errors.append(f"{segment.id}: {str(e)}")
                    continue
            
            self.translations[segment.id] = translated_text
            self.progress.translated_segments += 1
            
            # Report progress
            if progress_callback:
                progress_callback(self.progress)
        
        # Save translation memory
        if self.translation_memory:
            self.translation_memory.save()
        
        self.progress.current_segment = None
        return self.translations
    
    def translate_segment(self, segment_id: str, text: str) -> str:
        """Translate a single segment."""
        source_lang = self.config.source_lang
        target_lang = self.config.target_lang
        
        # Try translation memory first
        translated_text = None
        if self.config.use_cache and self.translation_memory:
            translated_text = self.translation_memory.lookup(
                text, source_lang, target_lang
            )
        
        if translated_text is None:
            translated_text = self.translator.translate(
                text, source_lang, target_lang
            )
            
            # Save to translation memory
            if self.translation_memory:
                self.translation_memory.add(
                    text, translated_text, source_lang, target_lang
                )
        
        self.translations[segment_id] = translated_text
        return translated_text
    
    def save_translations(self, original_file: str, output_file: Optional[str] = None) -> str:
        """Save translations back to an RPY file."""
        if not self.translations:
            raise ValueError("No translations to save")
        
        reinserter = Reinserter(original_file)
        return reinserter.reinsert(self.translations, output_file)
    
    def export_translations(self, output_file: str, format: str = "json") -> str:
        """Export translations to a file."""
        if format == "json":
            import json
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(self.translations, f, ensure_ascii=False, indent=2)
        elif format == "csv":
            import csv
            with open(output_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['segment_id', 'source', 'target'])
                for seg in self.segments:
                    if seg.id in self.translations:
                        text = self._extract_text(seg)
                        writer.writerow([seg.id, text, self.translations[seg.id]])
        elif format == "tmx":
            return self._export_tmx(output_file)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return output_file
    
    def _export_tmx(self, output_file: str) -> str:
        """Export translations as TMX file."""
        source_lang = self.config.source_lang
        target_lang = self.config.target_lang
        
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<!DOCTYPE tmx SYSTEM "tmx14.dtd">',
                 '<tmx version="1.4">',
                 '  <header creationtool="RpyTranslator" creationtoolversion="1.0"',
                 f'    srclang="{source_lang}" adminlang="en"',
                 '    datatype="PlainText" segtype="sentence">',
                 '  </header>',
                 '  <body>']
        
        for seg in self.segments:
            if seg.id in self.translations:
                text = self._extract_text(seg)
                target = self.translations[seg.id]
                
                lines.append('    <tu>')
                lines.append(f'      <tuv xml:lang="{source_lang}"><seg>{_escape_xml(text)}</seg></tuv>')
                lines.append(f'      <tuv xml:lang="{target_lang}"><seg>{_escape_xml(target)}</seg></tuv>')
                lines.append('    </tu>')
        
        lines.append('  </body>')
        lines.append('</tmx>')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        return output_file
    
    def _extract_text(self, segment: Segment) -> str:
        """Extract the translatable text from a segment."""
        # Try different patterns
        # Pattern 1: _("...")
        match = re.search(r'_ \( ["\'](.+?)["\']', segment.old_line)
        if match:
            return match.group(1).replace('\\"', '"')
        
        # Pattern 2: character("...")
        match = re.search(r'(\w+)\s*\(\s*["\'](.+?)["\']', segment.old_line)
        if match:
            return match.group(2).replace('\\"', '"')
        
        # Pattern 3: translate block
        match = re.search(r'"([^"\\]*(?:\\.[^"\\]*)*)"', segment.old_line)
        if match:
            return match.group(1).replace('\\"', '"')
        
        return ""
    
    def get_segment_text(self, segment_id: str) -> Optional[str]:
        """Get the original text for a segment."""
        for seg in self.segments:
            if seg.id == segment_id:
                return self._extract_text(seg)
        return None
    
    def get_translation(self, segment_id: str) -> Optional[str]:
        """Get the translation for a segment."""
        return self.translations.get(segment_id)
    
    def set_translation(self, segment_id: str, translation: str) -> None:
        """Manually set a translation for a segment."""
        self.translations[segment_id] = translation
        
        # Also add to translation memory
        text = self.get_segment_text(segment_id)
        if text and self.translation_memory:
            self.translation_memory.add(
                text, translation,
                self.config.source_lang, self.config.target_lang
            )
    
    def get_progress(self) -> TranslationProgress:
        """Get current translation progress."""
        return self.progress
    
    def get_stats(self) -> Dict[str, int]:
        """Get translation statistics."""
        return {
            "total": len(self.segments),
            "translated": len(self.translations),
            "remaining": len(self.segments) - len(self.translations),
            "errors": len(self.progress.errors)
        }


def _escape_xml(text: str) -> str:
    """Escape special characters for XML."""
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&apos;'))


def create_translator(engine: TranslationEngine, config: Optional[Config] = None) -> TranslatorCore:
    """Factory function to create a translator instance."""
    return TranslatorCore(engine, config)
