"""
Unit tests for PDF document processor.
"""
import pytest
import os
import tempfile
from unittest.mock import Mock, patch, mock_open

from processors.pdf_processor import PDFProcessor
from processors.base_processor import ProcessingError


class TestPDFProcessor:
    """Test cases for PDFProcessor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = PDFProcessor()
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
        self.sample_pdf_path = os.path.join(self.fixtures_dir, 'sample.pdf')
    
    def test_initialization(self):
        """Test PDFProcessor initialization."""
        assert self.processor.supported_extensions == ['.pdf']
        assert isinstance(self.processor, PDFProcessor)
    
    def test_extract_text_success(self):
        """Test successful text extraction from PDF."""
        if not os.path.exists(self.sample_pdf_path):
            pytest.skip("Sample PDF not available")
        
        text = self.processor.extract_text(self.sample_pdf_path)
        
        assert isinstance(text, str)
        assert len(text) > 0
        # Should contain content from the sample PDF
        assert "Sample PDF Document" in text or "test" in text.lower()
    
    def test_extract_text_file_not_found(self):
        """Test text extraction with non-existent file."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("nonexistent.pdf")
        
        assert "PDF file not found" in str(exc_info.value)
    
    @patch('builtins.open', side_effect=Exception("Mock error"))
    def test_extract_text_processing_error(self, mock_file):
        """Test text extraction with processing error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("test.pdf")
        
        assert "Failed to extract text from PDF" in str(exc_info.value)
    
    def test_extract_metadata_success(self):
        """Test successful metadata extraction from PDF."""
        if not os.path.exists(self.sample_pdf_path):
            pytest.skip("Sample PDF not available")
        
        metadata = self.processor.extract_metadata(self.sample_pdf_path)
        
        assert isinstance(metadata, dict)
        assert 'file_size' in metadata
        assert 'page_count' in metadata
        assert 'is_encrypted' in metadata
        assert 'file_extension' in metadata
        assert 'processor_type' in metadata
        
        assert metadata['file_extension'] == '.pdf'
        assert metadata['processor_type'] == 'PDFProcessor'
        assert isinstance(metadata['page_count'], int)
        assert metadata['page_count'] > 0
        assert isinstance(metadata['file_size'], int)
        assert metadata['file_size'] > 0
        assert isinstance(metadata['is_encrypted'], bool)
    
    def test_extract_metadata_file_not_found(self):
        """Test metadata extraction with non-existent file."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_metadata("nonexistent.pdf")
        
        assert "PDF file not found" in str(exc_info.value)
    
    @patch('builtins.open', side_effect=Exception("Mock error"))
    def test_extract_metadata_processing_error(self, mock_file):
        """Test metadata extraction with processing error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_metadata("test.pdf")
        
        assert "Failed to extract metadata from PDF" in str(exc_info.value)
    
    def test_is_pdf_readable_success(self):
        """Test PDF readability check for valid PDF."""
        if not os.path.exists(self.sample_pdf_path):
            pytest.skip("Sample PDF not available")
        
        is_readable = self.processor.is_pdf_readable(self.sample_pdf_path)
        
        assert isinstance(is_readable, bool)
        assert is_readable is True
    
    def test_is_pdf_readable_nonexistent_file(self):
        """Test PDF readability check for non-existent file."""
        is_readable = self.processor.is_pdf_readable("nonexistent.pdf")
        
        assert is_readable is False
    
    @patch('builtins.open', side_effect=Exception("Mock error"))
    def test_is_pdf_readable_error(self, mock_file):
        """Test PDF readability check with error."""
        is_readable = self.processor.is_pdf_readable("test.pdf")
        
        assert is_readable is False
    
    def test_validate_file_pdf_extension(self):
        """Test file validation for PDF extension."""
        # Create a temporary PDF file
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is True
        finally:
            os.unlink(temp_path)
    
    def test_validate_file_non_pdf_extension(self):
        """Test file validation for non-PDF extension."""
        # Create a temporary non-PDF file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is False
        finally:
            os.unlink(temp_path)
    
    def test_process_document_integration(self):
        """Test complete document processing integration."""
        if not os.path.exists(self.sample_pdf_path):
            pytest.skip("Sample PDF not available")
        
        result = self.processor.process_document(self.sample_pdf_path)
        
        assert result.filename == "sample.pdf"
        assert result.file_type == ".pdf"
        assert len(result.content) > 0
        assert result.word_count > 0
        assert result.page_count is not None
        assert result.page_count > 0
        assert result.processing_status == 'completed'
        assert 'file_size' in result.metadata
        assert 'processor_type' in result.metadata
    
    @patch('processors.pdf_processor.PdfReader')
    def test_extract_text_with_empty_pages(self, mock_pdf_reader):
        """Test text extraction handling empty pages."""
        # Mock PDF with empty and non-empty pages
        mock_page1 = Mock()
        mock_page1.extract_text.return_value = ""  # Empty page
        mock_page2 = Mock()
        mock_page2.extract_text.return_value = "Page 2 content"
        mock_page3 = Mock()
        mock_page3.extract_text.return_value = "   "  # Whitespace only
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page1, mock_page2, mock_page3]
        mock_pdf_reader.return_value = mock_reader
        
        with patch('builtins.open', mock_open()):
            text = self.processor.extract_text("test.pdf")
        
        assert text == "Page 2 content"
    
    @patch('processors.pdf_processor.PdfReader')
    def test_extract_text_with_page_error(self, mock_pdf_reader):
        """Test text extraction handling page extraction errors."""
        # Mock PDF with one good page and one error page
        mock_page1 = Mock()
        mock_page1.extract_text.return_value = "Page 1 content"
        mock_page2 = Mock()
        mock_page2.extract_text.side_effect = Exception("Page error")
        
        mock_reader = Mock()
        mock_reader.pages = [mock_page1, mock_page2]
        mock_pdf_reader.return_value = mock_reader
        
        with patch('builtins.open', mock_open()):
            text = self.processor.extract_text("test.pdf")
        
        assert text == "Page 1 content"
    
    @patch('processors.pdf_processor.PdfReader')
    def test_extract_metadata_with_pdf_metadata(self, mock_pdf_reader):
        """Test metadata extraction with PDF metadata present."""
        # Mock PDF metadata
        mock_metadata = Mock()
        mock_metadata.title = "Test Title"
        mock_metadata.author = "Test Author"
        mock_metadata.subject = "Test Subject"
        mock_metadata.creator = "Test Creator"
        mock_metadata.producer = "Test Producer"
        mock_metadata.creation_date = "2023-01-01"
        mock_metadata.modification_date = "2023-01-02"
        
        mock_reader = Mock()
        mock_reader.pages = [Mock(), Mock()]  # 2 pages
        mock_reader.metadata = mock_metadata
        mock_reader.is_encrypted = False
        mock_pdf_reader.return_value = mock_reader
        
        with patch('builtins.open', mock_open()):
            with patch.object(self.processor, 'get_file_size', return_value=1024):
                metadata = self.processor.extract_metadata("test.pdf")
        
        assert metadata['title'] == "Test Title"
        assert metadata['author'] == "Test Author"
        assert metadata['subject'] == "Test Subject"
        assert metadata['creator'] == "Test Creator"
        assert metadata['producer'] == "Test Producer"
        assert metadata['creation_date'] == "2023-01-01"
        assert metadata['modification_date'] == "2023-01-02"
        assert metadata['page_count'] == 2
        assert metadata['is_encrypted'] is False