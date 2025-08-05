"""
Unit tests for TXT document processor.
"""
import pytest
import os
import tempfile
from unittest.mock import Mock, patch, mock_open

from processors.txt_processor import TXTProcessor
from processors.base_processor import ProcessingError


class TestTXTProcessor:
    """Test cases for TXTProcessor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = TXTProcessor()
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
        self.sample_txt_path = os.path.join(self.fixtures_dir, 'sample.txt')
    
    def test_initialization(self):
        """Test TXTProcessor initialization."""
        assert self.processor.supported_extensions == ['.txt']
        assert isinstance(self.processor, TXTProcessor)
    
    def test_extract_text_success(self):
        """Test successful text extraction from TXT."""
        if not os.path.exists(self.sample_txt_path):
            pytest.skip("Sample TXT not available")
        
        text = self.processor.extract_text(self.sample_txt_path)
        
        assert isinstance(text, str)
        assert len(text) > 0
        # Should contain content from the sample TXT
        assert "Sample Text Document" in text
    
    def test_extract_text_file_not_found(self):
        """Test text extraction with non-existent file."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("nonexistent.txt")
        
        assert "TXT file not found" in str(exc_info.value)
    
    @patch('builtins.open', side_effect=PermissionError("Permission denied"))
    def test_extract_text_permission_error(self, mock_file):
        """Test text extraction with permission error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("test.txt")
        
        assert "Permission denied accessing file" in str(exc_info.value)
    
    def test_extract_text_with_different_encodings(self):
        """Test text extraction with different encodings."""
        # Create temporary files with different encodings
        test_content = "Test content with special characters: áéíóú"
        
        # Test UTF-8
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', encoding='utf-8', delete=False) as f:
            f.write(test_content)
            utf8_path = f.name
        
        try:
            text = self.processor.extract_text(utf8_path)
            assert test_content in text
        finally:
            os.unlink(utf8_path)
    
    @patch('builtins.open')
    def test_extract_text_encoding_error(self, mock_open_func):
        """Test text extraction with encoding errors."""
        # Mock open to raise UnicodeDecodeError for all encodings
        mock_open_func.side_effect = UnicodeDecodeError('utf-8', b'', 0, 1, 'invalid start byte')
        
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("test.txt")
        
        assert "Unable to decode text file with supported encodings" in str(exc_info.value)
    
    def test_extract_metadata_success(self):
        """Test successful metadata extraction from TXT."""
        if not os.path.exists(self.sample_txt_path):
            pytest.skip("Sample TXT not available")
        
        metadata = self.processor.extract_metadata(self.sample_txt_path)
        
        assert isinstance(metadata, dict)
        assert 'file_size' in metadata
        assert 'character_count' in metadata
        assert 'line_count' in metadata
        assert 'word_count' in metadata
        assert 'estimated_reading_time_minutes' in metadata
        assert 'encoding' in metadata
        assert 'is_empty' in metadata
        assert 'has_line_breaks' in metadata
        assert 'paragraph_count' in metadata
        assert 'file_extension' in metadata
        assert 'processor_type' in metadata
        assert 'page_count' in metadata
        
        assert metadata['file_extension'] == '.txt'
        assert metadata['processor_type'] == 'TXTProcessor'
        assert isinstance(metadata['character_count'], int)
        assert isinstance(metadata['line_count'], int)
        assert isinstance(metadata['word_count'], int)
        assert isinstance(metadata['page_count'], int)
        assert metadata['page_count'] > 0
        assert isinstance(metadata['file_size'], int)
        assert metadata['file_size'] > 0
        assert isinstance(metadata['is_empty'], bool)
        assert metadata['is_empty'] is False
    
    def test_extract_metadata_empty_file(self):
        """Test metadata extraction from empty file."""
        # Create empty temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            empty_path = f.name
        
        try:
            metadata = self.processor.extract_metadata(empty_path)
            
            assert metadata['is_empty'] is True
            assert metadata['character_count'] == 0
            assert metadata['word_count'] == 0
            assert metadata['line_count'] == 0  # Empty file has zero lines
            assert metadata['page_count'] == 1  # Minimum 1 page
        finally:
            os.unlink(empty_path)
    
    def test_detect_encoding(self):
        """Test encoding detection."""
        # Create temporary files with different encodings
        test_content = "Test content"
        
        # Test UTF-8
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', encoding='utf-8', delete=False) as f:
            f.write(test_content)
            utf8_path = f.name
        
        try:
            encoding = self.processor._detect_encoding(utf8_path)
            assert encoding in ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
        finally:
            os.unlink(utf8_path)
    
    def test_detect_encoding_unknown(self):
        """Test encoding detection for unknown encoding."""
        with patch('builtins.open', side_effect=UnicodeDecodeError('utf-8', b'', 0, 1, 'invalid')):
            encoding = self.processor._detect_encoding("test.txt")
            assert encoding == 'unknown'
    
    def test_get_text_statistics_success(self):
        """Test text statistics generation."""
        if not os.path.exists(self.sample_txt_path):
            pytest.skip("Sample TXT not available")
        
        stats = self.processor.get_text_statistics(self.sample_txt_path)
        
        assert isinstance(stats, dict)
        assert 'total_characters' in stats
        assert 'characters_no_spaces' in stats
        assert 'total_words' in stats
        assert 'unique_words' in stats
        assert 'total_sentences' in stats
        assert 'total_paragraphs' in stats
        assert 'total_lines' in stats
        assert 'average_words_per_sentence' in stats
        assert 'average_characters_per_word' in stats
        
        assert isinstance(stats['total_characters'], int)
        assert isinstance(stats['total_words'], int)
        assert isinstance(stats['unique_words'], int)
        assert stats['total_characters'] > 0
        assert stats['total_words'] > 0
        assert stats['unique_words'] > 0
    
    def test_get_text_statistics_empty_content(self):
        """Test text statistics for empty content."""
        with patch.object(self.processor, 'extract_text', return_value=''):
            stats = self.processor.get_text_statistics("test.txt")
            
            assert stats['total_characters'] == 0
            assert stats['total_words'] == 0
            assert stats['unique_words'] == 0
            assert stats['average_words_per_sentence'] == 0
            assert stats['average_characters_per_word'] == 0
    
    def test_is_text_readable_success(self):
        """Test text readability check for valid TXT."""
        if not os.path.exists(self.sample_txt_path):
            pytest.skip("Sample TXT not available")
        
        is_readable = self.processor.is_text_readable(self.sample_txt_path)
        
        assert isinstance(is_readable, bool)
        assert is_readable is True
    
    def test_is_text_readable_error(self):
        """Test text readability check with error."""
        is_readable = self.processor.is_text_readable("nonexistent.txt")
        
        assert is_readable is False
    
    def test_get_content_preview_short_content(self):
        """Test content preview for short content."""
        short_content = "This is short content."
        
        with patch.object(self.processor, 'extract_text', return_value=short_content):
            preview = self.processor.get_content_preview("test.txt", max_chars=500)
            
            assert preview == short_content
    
    def test_get_content_preview_long_content(self):
        """Test content preview for long content."""
        long_content = "This is a very long content " * 50  # Make it long
        
        with patch.object(self.processor, 'extract_text', return_value=long_content):
            preview = self.processor.get_content_preview("test.txt", max_chars=100)
            
            assert len(preview) <= 104  # 100 + "..." = 103, but might be truncated at word boundary
            assert preview.endswith("...")
    
    def test_get_content_preview_word_boundary(self):
        """Test content preview truncation at word boundary."""
        content = "This is a test content with multiple words that should be truncated properly"
        
        with patch.object(self.processor, 'extract_text', return_value=content):
            preview = self.processor.get_content_preview("test.txt", max_chars=30)
            
            assert preview.endswith("...")
            assert len(preview) <= 33  # 30 + "..." but might be shorter due to word boundary
    
    def test_validate_file_txt_extension(self):
        """Test file validation for TXT extension."""
        # Create a temporary TXT file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is True
        finally:
            os.unlink(temp_path)
    
    def test_validate_file_non_txt_extension(self):
        """Test file validation for non-TXT extension."""
        # Create a temporary non-TXT file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is False
        finally:
            os.unlink(temp_path)
    
    def test_process_document_integration(self):
        """Test complete document processing integration."""
        if not os.path.exists(self.sample_txt_path):
            pytest.skip("Sample TXT not available")
        
        result = self.processor.process_document(self.sample_txt_path)
        
        assert result.filename == "sample.txt"
        assert result.file_type == ".txt"
        assert len(result.content) > 0
        assert result.word_count > 0
        assert result.page_count is not None
        assert result.page_count > 0
        assert result.processing_status == 'completed'
        assert 'file_size' in result.metadata
        assert 'processor_type' in result.metadata
        assert 'character_count' in result.metadata
    
    @patch.object(TXTProcessor, 'extract_text', side_effect=ProcessingError("Test error"))
    def test_extract_metadata_processing_error(self, mock_extract):
        """Test metadata extraction with processing error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_metadata("test.txt")
        
        assert "Test error" in str(exc_info.value)
    
    @patch.object(TXTProcessor, 'extract_text', side_effect=Exception("Generic error"))
    def test_get_text_statistics_error(self, mock_extract):
        """Test text statistics with error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.get_text_statistics("test.txt")
        
        assert "Failed to analyze text statistics" in str(exc_info.value)
    
    @patch.object(TXTProcessor, 'extract_text', side_effect=Exception("Generic error"))
    def test_get_content_preview_error(self, mock_extract):
        """Test content preview with error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.get_content_preview("test.txt")
        
        assert "Failed to generate content preview" in str(exc_info.value)