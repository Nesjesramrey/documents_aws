"""
Unit tests for base document processor functionality.
"""
import pytest
import os
import tempfile
from datetime import datetime
from unittest.mock import Mock, patch

from processors.base_processor import BaseProcessor, ProcessedDocument, ProcessingError


class MockProcessor(BaseProcessor):
    """Mock processor for testing base functionality."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.txt', '.mock']
    
    def extract_text(self, file_path: str) -> str:
        """Mock text extraction."""
        if 'error' in file_path:
            raise ProcessingError("Mock extraction error")
        return "Mock extracted text content"
    
    def extract_metadata(self, file_path: str) -> dict:
        """Mock metadata extraction."""
        if 'error' in file_path:
            raise ProcessingError("Mock metadata error")
        return {
            'file_size': 1024,
            'page_count': 1,
            'author': 'Test Author'
        }


class TestBaseProcessor:
    """Test cases for BaseProcessor abstract class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = MockProcessor()
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def create_temp_file(self, filename: str, content: str = "test content") -> str:
        """Create a temporary file for testing."""
        file_path = os.path.join(self.temp_dir, filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return file_path
    
    def test_process_document_success(self):
        """Test successful document processing."""
        file_path = self.create_temp_file("test.txt")
        
        result = self.processor.process_document(file_path)
        
        assert isinstance(result, ProcessedDocument)
        assert result.filename == "test.txt"
        assert result.file_type == ".txt"
        assert result.content == "Mock extracted text content"
        assert result.word_count == 4  # "Mock extracted text content"
        assert result.metadata['file_size'] == 1024
        assert result.metadata['page_count'] == 1
        assert result.processing_status == 'completed'
        assert isinstance(result.upload_timestamp, datetime)
    
    def test_process_document_with_extraction_error(self):
        """Test document processing when text extraction fails."""
        file_path = self.create_temp_file("error_test.txt")
        
        result = self.processor.process_document(file_path)
        
        assert isinstance(result, ProcessedDocument)
        assert result.filename == "error_test.txt"
        assert result.file_type == ".txt"
        assert result.content == ""
        assert result.word_count == 0
        assert result.metadata == {}
        assert result.page_count is None
        assert result.processing_status.startswith('failed:')
        assert isinstance(result.upload_timestamp, datetime)
    
    def test_validate_file_exists_and_supported(self):
        """Test file validation for existing supported file."""
        file_path = self.create_temp_file("test.txt")
        
        assert self.processor.validate_file(file_path) is True
    
    def test_validate_file_not_exists(self):
        """Test file validation for non-existent file."""
        file_path = os.path.join(self.temp_dir, "nonexistent.txt")
        
        assert self.processor.validate_file(file_path) is False
    
    def test_validate_file_unsupported_extension(self):
        """Test file validation for unsupported file extension."""
        file_path = self.create_temp_file("test.pdf")
        
        assert self.processor.validate_file(file_path) is False
    
    def test_get_file_size_success(self):
        """Test getting file size for existing file."""
        content = "test content for size calculation"
        file_path = self.create_temp_file("test.txt", content)
        
        size = self.processor.get_file_size(file_path)
        
        assert size > 0
        assert size == len(content.encode('utf-8'))
    
    def test_get_file_size_nonexistent_file(self):
        """Test getting file size for non-existent file."""
        file_path = os.path.join(self.temp_dir, "nonexistent.txt")
        
        size = self.processor.get_file_size(file_path)
        
        assert size == 0
    
    def test_supported_extensions_initialization(self):
        """Test that supported extensions are properly initialized."""
        assert hasattr(self.processor, 'supported_extensions')
        assert '.txt' in self.processor.supported_extensions
        assert '.mock' in self.processor.supported_extensions
    
    def test_abstract_methods_must_be_implemented(self):
        """Test that abstract methods must be implemented in subclasses."""
        with pytest.raises(TypeError):
            # This should fail because BaseProcessor is abstract
            BaseProcessor()


class TestProcessedDocument:
    """Test cases for ProcessedDocument dataclass."""
    
    def test_processed_document_creation(self):
        """Test creating a ProcessedDocument instance."""
        timestamp = datetime.now()
        metadata = {'file_size': 1024, 'author': 'Test'}
        
        doc = ProcessedDocument(
            filename="test.txt",
            file_type=".txt",
            content="Test content",
            metadata=metadata,
            word_count=2,
            page_count=1,
            upload_timestamp=timestamp,
            processing_status="completed"
        )
        
        assert doc.filename == "test.txt"
        assert doc.file_type == ".txt"
        assert doc.content == "Test content"
        assert doc.metadata == metadata
        assert doc.word_count == 2
        assert doc.page_count == 1
        assert doc.upload_timestamp == timestamp
        assert doc.processing_status == "completed"


class TestProcessingError:
    """Test cases for ProcessingError exception."""
    
    def test_processing_error_creation(self):
        """Test creating a ProcessingError."""
        error_message = "Test processing error"
        error = ProcessingError(error_message)
        
        assert str(error) == error_message
        assert isinstance(error, Exception)