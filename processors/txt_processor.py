"""
TXT document processor for plain text files.
"""
import os
from typing import Dict, Any
from .base_processor import BaseProcessor, ProcessingError


class TXTProcessor(BaseProcessor):
    """Processor for plain text documents."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.txt']
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from TXT file.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Extracted text content
            
        Raises:
            ProcessingError: If text extraction fails
        """
        try:
            # Try different encodings to handle various text files
            encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                        return content
                except UnicodeDecodeError:
                    continue
            
            # If all encodings fail, raise an error
            raise ProcessingError(f"Unable to decode text file with supported encodings: {file_path}")
            
        except FileNotFoundError:
            raise ProcessingError(f"TXT file not found: {file_path}")
        except PermissionError:
            raise ProcessingError(f"Permission denied accessing file: {file_path}")
        except Exception as e:
            raise ProcessingError(f"Failed to extract text from TXT file: {str(e)}")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from TXT file.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Dictionary containing TXT metadata
            
        Raises:
            ProcessingError: If metadata extraction fails
        """
        try:
            metadata = {}
            
            # Get file size
            metadata['file_size'] = self.get_file_size(file_path)
            
            # Extract text to analyze content
            content = self.extract_text(file_path)
            
            # Basic text statistics
            metadata['character_count'] = len(content)
            metadata['line_count'] = len(content.splitlines())
            metadata['word_count'] = len(content.split()) if content.strip() else 0
            
            # Estimate reading time (average 200 words per minute)
            metadata['estimated_reading_time_minutes'] = max(1, metadata['word_count'] // 200)
            
            # Detect encoding used
            metadata['encoding'] = self._detect_encoding(file_path)
            
            # Check for empty file
            metadata['is_empty'] = len(content.strip()) == 0
            
            # Basic content analysis
            metadata['has_line_breaks'] = '\n' in content
            metadata['paragraph_count'] = len([p for p in content.split('\n\n') if p.strip()])
            
            # File information
            metadata['file_extension'] = os.path.splitext(file_path)[1].lower()
            metadata['processor_type'] = 'TXTProcessor'
            
            # Estimate page count (assuming ~250 words per page)
            metadata['page_count'] = max(1, (metadata['word_count'] + 249) // 250)
            
            return metadata
            
        except ProcessingError:
            # Re-raise processing errors from extract_text
            raise
        except Exception as e:
            raise ProcessingError(f"Failed to extract metadata from TXT file: {str(e)}")
    
    def _detect_encoding(self, file_path: str) -> str:
        """
        Detect the encoding of a text file.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Detected encoding name
        """
        encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    file.read()
                    return encoding
            except UnicodeDecodeError:
                continue
        
        return 'unknown'
    
    def get_text_statistics(self, file_path: str) -> Dict[str, Any]:
        """
        Get detailed text statistics.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            Dictionary containing detailed text statistics
            
        Raises:
            ProcessingError: If analysis fails
        """
        try:
            content = self.extract_text(file_path)
            
            # Split into words and sentences
            words = content.split()
            sentences = [s.strip() for s in content.replace('!', '.').replace('?', '.').split('.') if s.strip()]
            
            statistics = {
                'total_characters': len(content),
                'characters_no_spaces': len(content.replace(' ', '')),
                'total_words': len(words),
                'unique_words': len(set(word.lower().strip('.,!?;:"()[]{}') for word in words)),
                'total_sentences': len(sentences),
                'total_paragraphs': len([p for p in content.split('\n\n') if p.strip()]),
                'total_lines': len(content.splitlines()),
                'average_words_per_sentence': len(words) / len(sentences) if sentences else 0,
                'average_characters_per_word': sum(len(word) for word in words) / len(words) if words else 0,
            }
            
            return statistics
            
        except Exception as e:
            raise ProcessingError(f"Failed to analyze text statistics: {str(e)}")
    
    def is_text_readable(self, file_path: str) -> bool:
        """
        Check if text file is readable.
        
        Args:
            file_path: Path to the TXT file
            
        Returns:
            True if text is readable, False otherwise
        """
        try:
            self.extract_text(file_path)
            return True
        except Exception:
            return False
    
    def get_content_preview(self, file_path: str, max_chars: int = 500) -> str:
        """
        Get a preview of the text content.
        
        Args:
            file_path: Path to the TXT file
            max_chars: Maximum number of characters to return
            
        Returns:
            Preview of the text content
            
        Raises:
            ProcessingError: If preview generation fails
        """
        try:
            content = self.extract_text(file_path)
            
            if len(content) <= max_chars:
                return content
            
            # Truncate at word boundary if possible
            truncated = content[:max_chars]
            last_space = truncated.rfind(' ')
            
            if last_space > max_chars * 0.8:  # If we can find a space in the last 20%
                truncated = truncated[:last_space]
            
            return truncated + "..."
            
        except Exception as e:
            raise ProcessingError(f"Failed to generate content preview: {str(e)}")