import re

class TextCleaner:
    """
    Cleans and normalizes text for processing.
    """
    
    @staticmethod
    def clean(text: str) -> str:
        """
        Removes noise, normalizes whitespace, preserves headings.
        """
        if not text:
            return ""
            
        # Normalize whitespace, replace multiple spaces/tabs with single space
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Normalize newline, (max 2 newlines to preserve paragraph breaks
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        # Remove very short lines that might be noise
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if len(line) < 3 and not re.match(r'^\d+$', line): 
                continue
            cleaned_lines.append(line)
            
        return "\n".join(cleaned_lines).strip()
