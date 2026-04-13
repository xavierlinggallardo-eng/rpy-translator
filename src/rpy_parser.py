__all__ = ["parse_rpy_file", "extract_translatable_strings", "Segment"]


import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Segment:
    """Represents a translatable string segment from RPY file."""
    id: str
    old_line: str
    translated: Optional[str] = None
    is_translated: bool = False
    context: str = ""


def _extract_string_content(s: str) -> str:
    """Extract the content inside quotes, handling escapes."""
    if len(s) < 2:
        return s
    first_quote = s.find('"')
    last_quote = s.rfind('"')
    if first_quote == -1 or first_quote == last_quote:
        return s
    content = s[first_quote + 1:last_quote]
    content = content.replace('\\"', '"')
    content = content.replace('\\\\', '\\')
    return content


def _is_translatable_string(line: str) -> bool:
    """Check if a line contains translatable content."""
    stripped = line.strip()
    if not stripped or stripped.startswith('#'):
        return False
    
    # Skip empty lines and python blocks
    if stripped.startswith('python'):
        return False
    
    # Check for translatable patterns
    patterns = [
        r'_\(["\']',           # _("...")
        r'_\s*\(',             # _("...")
        r'translate\s+\w+\s*:', # translate language_string:
    ]
    
    for pattern in patterns:
        if re.search(pattern, line):
            return True
    
    # Check for character dialogue: word followed by ("
    if re.match(r'^\w+\s*\(.+\"', line.strip()):
        return True
    
    # Check for translate block strings (quoted strings in translate blocks)
    if re.match(r'^\s+"', line.strip()):
        return True
    
    return False


def _is_translate_block_start(line: str) -> bool:
    """Check if line starts a translate block."""
    return bool(re.match(r'^translate\s+\w+\s*:\s*$', line.strip()))


def _is_translate_block_end(line: str, in_block: bool) -> bool:
    """Check if line ends a translate block."""
    if not in_block:
        return False
    stripped = line.strip()
    # Non-empty, non-indented line ends the block
    if stripped and not line.startswith(' ') and not line.startswith('\t'):
        return True
    return False


def parse_rpy_file(filepath: str) -> List[Segment]:
    """Parse a Ren'Py file and extract translatable strings."""
    segments = []
    
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
    
    in_translate_block = False
    current_context = ""
    
    for i, line in enumerate(lines):
        original_line = line
        
        # Check for translate block start
        if _is_translate_block_start(line):
            in_translate_block = True
            current_context = f"translate block at line {i+1}"
            continue
        
        # Check for end of translate block
        if in_translate_block and _is_translate_block_end(line, in_translate_block):
            in_translate_block = False
            current_context = ""
        
        # Skip comments
        stripped = line.strip()
        if stripped.startswith('#'):
            continue
        
        # Skip empty lines
        if not stripped:
            continue
        
        # Skip python blocks
        if stripped.startswith('python'):
            continue
        
        # Handle _("...") pattern
        match = re.search(r'_ \( ["\'](.+?)["\']', line)
        if match:
            segment_id = f"line_{i+1}"
            segments.append(Segment(
                id=segment_id,
                old_line=original_line.strip(),
                context=current_context
            ))
            continue
        
        # Handle translate block strings (indented quoted strings)
        if in_translate_block:
            if re.match(r'^\s+"', line):
                match = re.search(r'"([^"\\]*(?:\\.[^"\\]*)*)"', line)
                if match:
                    content = match.group(1)
                    if content and not content.startswith('_'):
                        segment_id = f"line_{i+1}"
                        segments.append(Segment(
                            id=segment_id,
                            old_line=original_line.strip(),
                            context=current_context
                        ))
                continue
        
        # Handle character dialogue: character "text" or character("text")
        # Common characters: narrator, player, menu, etc.
        match = re.match(r'^(\w+)\s*(\(| )', line)
        if match:
            char_name = match.group(1)
            # Skip keywords
            if char_name in ('if', 'while', 'return', 'jump', 'call', 'show', 'hide', 
                           'scene', 'with', 'transform', 'define', 'default', 'label',
                           'menu', 'choice', 'else', 'elif', 'pass', 'break', 'continue'):
                pass
            else:
                # Check for "text" pattern
                if '"' in line:
                    match = re.search(r'"([^"\\]*(?:\\.[^"\\]*)*)"', line)
                    if match:
                        content = match.group(1)
                        if content:
                            segment_id = f"line_{i+1}"
                            segments.append(Segment(
                                id=segment_id,
                                old_line=original_line.strip(),
                                context=f"character dialogue: {char_name}"
                            ))
                            continue
    
    return segments


def extract_translatable_strings(filepath: str) -> List[str]:
    """Extract only the translatable string contents from a file."""
    segments = parse_rpy_file(filepath)
    strings = []
    
    for seg in segments:
        # Extract string content from the line
        match = re.search(r'_ \( ["\'](.+?)["\'](?:\s*,|\s*\))', seg.old_line)
        if match:
            content = match.group(1).replace('\\"', '"').replace('\\\\', '\\')
            strings.append(content)
            continue
        
        # Try character dialogue
        match = re.search(r'(\w+)\s*\(\s*["\'](.+?)["\']', seg.old_line)
        if match:
            content = match.group(2).replace('\\"', '"').replace('\\\\', '\\')
            strings.append(content)
            continue
        
        # Try translate block
        match = re.search(r'"([^"\\]*(?:\\.[^"\\]*)*)"', seg.old_line)
        if match:
            content = match.group(1).replace('\\"', '"').replace('\\\\', '\\')
            strings.append(content)
    
    return strings
