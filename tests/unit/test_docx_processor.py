"""
Unit tests for DOCX document processor.
"""
import pytest
import os
import tempfile
from unittest.mock import Mock, patch, mock_open

from processors.docx_processor import DOCXProcessor
from processors.base_processor import ProcessingError


class TestDOCXProcessor:
    """Test cases for DOCXProcessor."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DOCXProcessor()
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
        self.sample_docx_path = os.path.join(self.fixtures_dir, 'sample.docx')
    
    def test_initialization(self):
        """Test DOCXProcessor initialization."""
        assert self.processor.supported_extensions == ['.docx']
        assert isinstance(self.processor, DOCXProcessor)
    
    def test_extract_text_success(self):
        """Test successful text extraction from DOCX."""
        if not os.path.exists(self.sample_docx_path):
            pytest.skip("Sample DOCX not available")
        
        text = self.processor.extract_text(self.sample_docx_path)
        
        assert isinstance(text, str)
        assert len(text) > 0
        # Should contain content from the sample DOCX
        assert "Sample DOCX Document" in text or "test" in text.lower()
    
    def test_extract_text_file_not_found(self):
        """Test text extraction with non-existent file."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("nonexistent.docx")
        
        assert "Invalid DOCX file format" in str(exc_info.value)
    
    @patch('processors.docx_processor.Document', side_effect=Exception("Mock error"))
    def test_extract_text_processing_error(self, mock_document):
        """Test text extraction with processing error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_text("test.docx")
        
        assert "Failed to extract text from DOCX" in str(exc_info.value)
    
    def test_extract_metadata_success(self):
        """Test successful metadata extraction from DOCX."""
        if not os.path.exists(self.sample_docx_path):
            pytest.skip("Sample DOCX not available")
        
        metadata = self.processor.extract_metadata(self.sample_docx_path)
        
        assert isinstance(metadata, dict)
        assert 'file_size' in metadata
        assert 'paragraph_count' in metadata
        assert 'table_count' in metadata
        assert 'page_count' in metadata
        assert 'file_extension' in metadata
        assert 'processor_type' in metadata
        
        assert metadata['file_extension'] == '.docx'
        assert metadata['processor_type'] == 'DOCXProcessor'
        assert isinstance(metadata['paragraph_count'], int)
        assert isinstance(metadata['table_count'], int)
        assert isinstance(metadata['page_count'], int)
        assert metadata['page_count'] > 0
        assert isinstance(metadata['file_size'], int)
        assert metadata['file_size'] > 0
    
    def test_extract_metadata_file_not_found(self):
        """Test metadata extraction with non-existent file."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_metadata("nonexistent.docx")
        
        assert "Invalid DOCX file format" in str(exc_info.value)
    
    @patch('processors.docx_processor.Document', side_effect=Exception("Mock error"))
    def test_extract_metadata_processing_error(self, mock_document):
        """Test metadata extraction with processing error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.extract_metadata("test.docx")
        
        assert "Failed to extract metadata from DOCX" in str(exc_info.value)
    
    def test_is_docx_readable_success(self):
        """Test DOCX readability check for valid DOCX."""
        if not os.path.exists(self.sample_docx_path):
            pytest.skip("Sample DOCX not available")
        
        is_readable = self.processor.is_docx_readable(self.sample_docx_path)
        
        assert isinstance(is_readable, bool)
        assert is_readable is True
    
    def test_is_docx_readable_nonexistent_file(self):
        """Test DOCX readability check for non-existent file."""
        is_readable = self.processor.is_docx_readable("nonexistent.docx")
        
        assert is_readable is False
    
    @patch('processors.docx_processor.Document', side_effect=Exception("Mock error"))
    def test_is_docx_readable_error(self, mock_document):
        """Test DOCX readability check with error."""
        is_readable = self.processor.is_docx_readable("test.docx")
        
        assert is_readable is False
    
    def test_validate_file_docx_extension(self):
        """Test file validation for DOCX extension."""
        # Create a temporary DOCX file
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is True
        finally:
            os.unlink(temp_path)
    
    def test_validate_file_non_docx_extension(self):
        """Test file validation for non-DOCX extension."""
        # Create a temporary non-DOCX file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            assert self.processor.validate_file(temp_path) is False
        finally:
            os.unlink(temp_path)
    
    def test_process_document_integration(self):
        """Test complete document processing integration."""
        if not os.path.exists(self.sample_docx_path):
            pytest.skip("Sample DOCX not available")
        
        result = self.processor.process_document(self.sample_docx_path)
        
        assert result.filename == "sample.docx"
        assert result.file_type == ".docx"
        assert len(result.content) > 0
        assert result.word_count > 0
        assert result.page_count is not None
        assert result.page_count > 0
        assert result.processing_status == 'completed'
        assert 'file_size' in result.metadata
        assert 'processor_type' in result.metadata
    
    def test_estimate_page_count(self):
        """Test page count estimation."""
        # Mock document with known word count
        mock_doc = Mock()
        mock_paragraph1 = Mock()
        mock_paragraph1.text = "This is a test paragraph with ten words in it."
        mock_paragraph2 = Mock()
        mock_paragraph2.text = "Another paragraph with some more words for testing purposes."
        mock_doc.paragraphs = [mock_paragraph1, mock_paragraph2]
        mock_doc.tables = []
        
        page_count = self.processor._estimate_page_count(mock_doc)
        
        assert isinstance(page_count, int)
        assert page_count >= 1
    
    def test_estimate_page_count_with_tables(self):
        """Test page count estimation with tables."""
        # Mock document with paragraphs and tables
        mock_doc = Mock()
        mock_paragraph = Mock()
        mock_paragraph.text = "Test paragraph"
        mock_doc.paragraphs = [mock_paragraph]
        
        # Mock table
        mock_cell = Mock()
        mock_cell.text = "Table cell content"
        mock_row = Mock()
        mock_row.cells = [mock_cell]
        mock_table = Mock()
        mock_table.rows = [mock_row]
        mock_doc.tables = [mock_table]
        
        page_count = self.processor._estimate_page_count(mock_doc)
        
        assert isinstance(page_count, int)
        assert page_count >= 1
    
    def test_estimate_page_count_error_handling(self):
        """Test page count estimation error handling."""
        # Mock document that raises an error
        mock_doc = Mock()
        mock_doc.paragraphs = Mock(side_effect=Exception("Mock error"))
        
        page_count = self.processor._estimate_page_count(mock_doc)
        
        assert page_count == 1  # Should default to 1
    
    def test_get_document_structure_success(self):
        """Test document structure analysis."""
        if not os.path.exists(self.sample_docx_path):
            pytest.skip("Sample DOCX not available")
        
        structure = self.processor.get_document_structure(self.sample_docx_path)
        
        assert isinstance(structure, dict)
        assert 'total_paragraphs' in structure
        assert 'non_empty_paragraphs' in structure
        assert 'total_tables' in structure
        assert 'sections' in structure
        assert 'styles_used' in structure
        
        assert isinstance(structure['total_paragraphs'], int)
        assert isinstance(structure['non_empty_paragraphs'], int)
        assert isinstance(structure['total_tables'], int)
        assert isinstance(structure['sections'], int)
        assert isinstance(structure['styles_used'], list)
    
    @patch('processors.docx_processor.Document', side_effect=Exception("Mock error"))
    def test_get_document_structure_error(self, mock_document):
        """Test document structure analysis with error."""
        with pytest.raises(ProcessingError) as exc_info:
            self.processor.get_document_structure("test.docx")
        
        assert "Failed to analyze document structure" in str(exc_info.value)
    
    @patch('processors.docx_processor.Document')
    def test_extract_text_with_tables(self, mock_document):
        """Test text extraction including table content."""
        # Mock document with paragraphs and tables
        mock_paragraph = Mock()
        mock_paragraph.text = "Test paragraph"
        
        mock_cell1 = Mock()
        mock_cell1.text = "Cell 1"
        mock_cell2 = Mock()
        mock_cell2.text = "Cell 2"
        mock_row = Mock()
        mock_row.cells = [mock_cell1, mock_cell2]
        mock_table = Mock()
        mock_table.rows = [mock_row]
        
        mock_doc = Mock()
        mock_doc.paragraphs = [mock_paragraph]
        mock_doc.tables = [mock_table]
        mock_document.return_value = mock_doc
        
        text = self.processor.extract_text("test.docx")
        
        assert "Test paragraph" in text
        assert "Cell 1 | Cell 2" in text
    
    @patch('processors.docx_processor.Document')
    def test_extract_metadata_with_core_properties(self, mock_document):
        """Test metadata extraction with core properties."""
        # Mock core properties
        mock_core_props = Mock()
        mock_core_props.title = "Test Title"
        mock_core_props.author = "Test Author"
        mock_core_props.subject = "Test Subject"
        mock_core_props.keywords = "test, keywords"
        mock_core_props.comments = "Test comments"
        mock_core_props.category = "Test category"
        mock_core_props.created = "2023-01-01"
        mock_core_props.modified = "2023-01-02"
        mock_core_props.last_modified_by = "Test User"
        mock_core_props.revision = 1
        
        mock_doc = Mock()
        mock_doc.paragraphs = [Mock()]
        mock_doc.tables = []
        mock_doc.core_properties = mock_core_props
        mock_document.return_value = mock_doc
        
        with patch.object(self.processor, 'get_file_size', return_value=1024):
            with patch.object(self.processor, '_estimate_page_count', return_value=2):
                metadata = self.processor.extract_metadata("test.docx")
        
        assert metadata['title'] == "Test Title"
        assert metadata['author'] == "Test Author"
        assert metadata['subject'] == "Test Subject"
        assert metadata['keywords'] == "test, keywords"
        assert metadata['comments'] == "Test comments"
        assert metadata['category'] == "Test category"
        assert metadata['created'] == "2023-01-01"
        assert metadata['modified'] == "2023-01-02"
        assert metadata['last_modified_by'] == "Test User"
        assert metadata['revision'] == 1