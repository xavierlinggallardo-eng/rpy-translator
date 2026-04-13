__all__ = ["Reinserter", "reinsert_translations"]


import re
from typing import List, Dict, Optional, Tuple


class Reinserter:
    """Handles reinserting translated strings back into RPY files."""
    
    def __init__(self, original_file: str):
        self.original_file = original_file
        self.original_lines: List[str] = []
        self._load_file()
    
    def _load_file(self) -> None:
        """Load the original file content."""
        try:
            with open(self.original_file, 'r', encoding='utf-8', errors='ignore') as f:
                self.original_lines = f.readlines()
        except FileNotFoundError:
            self.original_lines = []
    
    def get_line_count(self) -> int:
        """Get the number of lines in the file."""
        return len(self.original_lines)
    
    def reinsert(self, translations: Dict[str, str], output_file: Optional[str] = None,
                 create_new_language: str = "spanish") -> str:
        """
        Reinsert translations into the RPY file.
        
        Args:
            translations: Dictionary mapping line identifiers to translated text
            output_file: Output file path (if None, overwrites original)
            create_new_language: Language identifier for new translation block
            
        Returns:
            The path to the output file
        """
        output_lines = self.original_lines.copy()
        
        # Track if we need to create new translate block
        translation_blocks = []
        
        for i, line in enumerate(output_lines):
            # Check if this line has a translation
            line_id = f"line_{i+1}"
            if line_id in translations:
                translated_text = translations[line_id]
                
                # Try to replace the string in the line
                # Handle different patterns
                replaced = False
                
                # Pattern 1: _("...")
                match = re.search(r'_ \( ["\'](.+?)["\'](?:\s*,|\s*\))', line)
                if match:
                    original_content = match.group(1)
                    # Escape for replacement
                    escaped_original = original_content.replace('"', '\\"')
                    escaped_translated = translated_text.replace('"', '\\"')
                    new_line = line.replace(
                        f'_("{escaped_original}"' if '"' in line else f"_('{escaped_original}'",
                        f'_("{escaped_translated}"' if '"' in line else f"_('{escaped_translated}'"
                    )
                    if new_line != line:
                        output_lines[i] = new_line
                        replaced = True
                
                # Pattern 2: character("...")
                if not replaced:
                    match = re.search(r'(\w+)\s*\(\s*["\'](.+?)["\']', line)
                    if match:
                        char_name = match.group(1)
                        original_content = match.group(2)
                        escaped_translated = translated_text.replace('"', '\\"')
                        new_line = line.replace(
                            f'{char_name}("{original_content}"',
                            f'{char_name}("{escaped_translated}"'
                        )
                        if new_line != line:
                            output_lines[i] = new_line
                            replaced = True
                
                # Pattern 3: translate block strings
                if not replaced:
                    # Find any remaining quoted strings
                    matches = re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', line)
                    if matches:
                        original_content = matches[0]
                        escaped_translated = translated_text.replace('"', '\\"')
                        new_line = line.replace(
                            f'"{original_content}"',
                            f'"{escaped_translated}"',
                            1
                        )
                        if new_line != line:
                            output_lines[i] = new_line
                            replaced = True
        
        # Write output
        output_path = output_file or self.original_file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(output_lines)
        
        return output_path
    
    def create_translation_file(self, translations: Dict[str, str],
                                source_lang: str = "en",
                                target_lang: str = "spanish",
                                output_file: Optional[str] = None) -> str:
        """
        Create a new translation file with the given translations.
        
        Args:
            translations: Dictionary mapping source text to translated text
            source_lang: Source language code
            target_lang: Target language code
            output_file: Output file path
            
        Returns:
            The path to the output file
        """
        output_path = output_file or f"{self.original_file}.{target_lang}"
        
        # Group translations by translate blocks
        lines = []
        
        # Add header
        lines.append(f"# Translation file: {target_lang}\n")
        lines.append(f"# Original: {self.original_file}\n")
        lines.append(f"# Source language: {source_lang}\n")
        lines.append(f"# Target language: {target_lang}\n")
        lines.append("\n")
        
        # Add translate block
        lines.append(f"translate {target_lang}:\n")
        
        for line_num, translated_text in translations.items():
            lines.append(f"    \"{translated_text}\"\n")
        
        lines.append("\n")
        
        # Write output
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(lines)
        
        return output_path
    
    def apply_tm_to_file(self, translations: List[Tuple[str, str]],
                         output_file: Optional[str] = None) -> str:
        """
        Apply translation memory entries to the file.
        
        Args:
            translations: List of (source, target) tuples
            output_file: Output file path
            
        Returns:
            The path to the output file
        """
        # Build dictionary from tuples
        trans_dict = {}
        for source, target in translations:
            trans_dict[source] = target
        
        return self.reinsert(trans_dict, output_file)


def reinsert_translations(original_file: str, translations: Dict[str, str],
                         output_file: Optional[str] = None) -> str:
    """Convenience function to reinsert translations."""
    reinserter = Reinserter(original_file)
    return reinserter.reinsert(translations, output_file)
