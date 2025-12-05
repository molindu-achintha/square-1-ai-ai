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
            
        # Normalize whitespace (replace multiple spaces/tabs with single space)
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Normalize newlines (max 2 newlines to preserve paragraph breaks)
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        # Remove very short lines that might be noise (e.g. page numbers standing alone)
        # Be careful not to remove headings. Headings usually don't end in punctuation.
        lines = text.split('\n')
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if len(line) < 3 and not re.match(r'^\d+$', line): # Keep page numbers if they are just digits? Or remove?
                # Let's remove standalone small junk but keep digits if they might be relevant (though usually noise in RAG)
                continue
            cleaned_lines.append(line)
            
        return "\n".join(cleaned_lines).strip()
