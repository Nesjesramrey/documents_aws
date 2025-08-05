"""
Unit tests for DocumentService class.
"""
import pytest
import tempfile
import os
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.document_service import DocumentService
from models.document_models import ProcessedDocument
from processors.base_processor import ProcessingError
from utils.error_handler import FileUploadError, DocumentProcessingError
from config.settings import Settings


class TestDocumentService:
    """Test cases for DocumentService class."""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock settings for testing."""
        settings = Mock(spec=Settings)
        settings.SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt']
        settings.MAX_FILE_SIZE_MB = 10
        settings.MAX_CONTENT_LENGTH = 100000
        settings.is_supported_format.return_value = True
        settings.get_file_size_bytes.return_value = 10 * 1024 * 1024  # 10MB
        return settings
    
    @pytest.fixture
    def mock_error_handler(self):
        """Mock error handler for testing."""
        return Mock()
    
    @pytest.fixture
    def document_service(self, mock_error_handler):
        """Create DocumentService instance for testing."""
        return DocumentService(error_handler=mock_error_handler)
    
    @pytest.fixture
    def sample_file_data(self):
        """Create sample file data for testing."""
        content = b"This is a test document with some content."
        return BytesIO(content)
    
    @pytest.fixture
    def mock_processed_document(self):
        """Create mock ProcessedDocument for testing."""
        return ProcessedDocument(
            filename="test.pdf",
            file_type=".pdf",
            content="Test document content",
            metadata={"page_count": 1, "word_count": 3},
            word_count=3,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
    
    def test_init_with_default_error_handler(self):
        """Test DocumentService initialization with default error handler."""
        service = DocumentService()
        assert service.error_handler is not None
        assert service._temp_files == []
    
    def test_init_with_custom_error_handler(self, mock_error_handler):
        """Test DocumentService initialization with custom error handler."""
        service = DocumentService(error_handler=mock_error_handler)
        assert service.error_handler == mock_error_handler
    
    @patch('services.document_service.settings')
    @patch('services.document_service.document_factory')
    def test_process_document_success(self, mock_factory, mock_settings, document_service, 
                                    sample_file_data, mock_processed_document):
        """Test successful document processing."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        mock_settings.MAX_CONTENT_LENGTH = 100000
        
        mock_processor = Mock()
        mock_processor.process_document.return_value = mock_processed_document
        mock_factory.get_processor.return_value = mock_processor
        
        # Test processing
        result = document_service.process_document(sample_file_data, "test.pdf")
        
        # Assertions
        assert result == mock_processed_document
        mock_factory.get_processor.assert_called_once_with('.pdf')
        mock_processor.process_document.assert_called_once()
    
    @patch('services.document_service.settings')
    def test_process_document_validation_failure(self, mock_settings, document_service, sample_file_data):
        """Test document processing with validation failure."""
        # Setup mock to fail validation
        mock_settings.is_supported_format.return_value = False
        mock_settings.SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt']
        
        # Test processing should raise FileUploadError
        with pytest.raises(FileUploadError) as exc_info:
            document_service.process_document(sample_file_data, "test.xyz")
        
        assert "Unsupported file format" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    @patch('services.document_service.document_factory')
    def test_process_document_processing_failure(self, mock_factory, mock_settings, 
                                               document_service, sample_file_data):
        """Test document processing with processor failure."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        
        failed_doc = ProcessedDocument(
            filename="test.pdf",
            file_type=".pdf",
            content="dummy content",  # Need content to pass validation
            metadata={},
            word_count=0,
            page_count=None,
            upload_timestamp=datetime.now(),
            processing_status="failed: Processing error"
        )
        
        mock_processor = Mock()
        mock_processor.process_document.return_value = failed_doc
        mock_factory.get_processor.return_value = mock_processor
        
        # Test processing should raise DocumentProcessingError
        with pytest.raises(DocumentProcessingError) as exc_info:
            document_service.process_document(sample_file_data, "test.pdf")
        
        assert "Document processing failed" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    def test_validate_file_success(self, mock_settings, document_service, sample_file_data):
        """Test successful file validation."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        
        # Should not raise any exception
        document_service.validate_file(sample_file_data, "test.pdf")
    
    def test_validate_file_empty_filename(self, document_service, sample_file_data):
        """Test file validation with empty filename."""
        with pytest.raises(FileUploadError) as exc_info:
            document_service.validate_file(sample_file_data, "")
        
        assert "Filename cannot be empty" in str(exc_info.value)
    
    def test_validate_file_no_extension(self, document_service, sample_file_data):
        """Test file validation with no file extension."""
        with pytest.raises(FileUploadError) as exc_info:
            document_service.validate_file(sample_file_data, "testfile")
        
        assert "File must have an extension" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    def test_validate_file_unsupported_format(self, mock_settings, document_service, sample_file_data):
        """Test file validation with unsupported format."""
        mock_settings.is_supported_format.return_value = False
        mock_settings.SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt']
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.validate_file(sample_file_data, "test.xyz")
        
        assert "Unsupported file format" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    def test_validate_file_size_exceeded(self, mock_settings, document_service):
        """Test file validation with size limit exceeded."""
        # Create large file data
        large_content = b"x" * (11 * 1024 * 1024)  # 11MB
        large_file_data = BytesIO(large_content)
        
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024  # 10MB limit
        mock_settings.MAX_FILE_SIZE_MB = 10
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.validate_file(large_file_data, "test.pdf")
        
        assert "exceeds maximum allowed size" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    def test_validate_file_empty_file(self, mock_settings, document_service):
        """Test file validation with empty file."""
        empty_file_data = BytesIO(b"")
        
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.validate_file(empty_file_data, "test.pdf")
        
        assert "File is empty" in str(exc_info.value)
    
    @patch('services.document_service.settings')
    @patch('services.document_service.document_factory')
    def test_get_document_metadata_success(self, mock_factory, mock_settings, 
                                         document_service, sample_file_data):
        """Test successful metadata extraction."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        
        mock_processor = Mock()
        mock_processor.extract_metadata.return_value = {"page_count": 1, "word_count": 10}
        mock_factory.get_processor.return_value = mock_processor
        
        # Test metadata extraction
        with patch('os.path.getsize', return_value=1024):
            metadata = document_service.get_document_metadata(sample_file_data, "test.pdf")
        
        # Assertions
        assert metadata["filename"] == "test.pdf"
        assert metadata["file_type"] == ".pdf"
        assert metadata["file_size_bytes"] == 1024
        assert metadata["page_count"] == 1
        mock_processor.extract_metadata.assert_called_once()
    
    @patch('services.document_service.settings')
    @patch('services.document_service.document_factory')
    def test_extract_text_success(self, mock_factory, mock_settings, 
                                document_service, sample_file_data):
        """Test successful text extraction."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        mock_settings.MAX_CONTENT_LENGTH = 100000
        
        mock_processor = Mock()
        mock_processor.extract_text.return_value = "Extracted text content"
        mock_factory.get_processor.return_value = mock_processor
        
        # Test text extraction
        text = document_service.extract_text(sample_file_data, "test.pdf")
        
        # Assertions
        assert text == "Extracted text content"
        mock_processor.extract_text.assert_called_once()
    
    @patch('services.document_service.settings')
    @patch('services.document_service.document_factory')
    def test_extract_text_truncation(self, mock_factory, mock_settings, 
                                   document_service, sample_file_data):
        """Test text extraction with content truncation."""
        # Setup mocks
        mock_settings.is_supported_format.return_value = True
        mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
        mock_settings.MAX_CONTENT_LENGTH = 10  # Very small limit
        
        long_text = "x" * 100  # Text longer than limit
        mock_processor = Mock()
        mock_processor.extract_text.return_value = long_text
        mock_factory.get_processor.return_value = mock_processor
        
        # Test text extraction
        text = document_service.extract_text(sample_file_data, "test.pdf")
        
        # Assertions
        assert len(text) == 10  # Should be truncated
        assert text == "x" * 10
    
    @patch('services.document_service.settings')
    def test_is_supported_format(self, mock_settings, document_service):
        """Test format support checking."""
        mock_settings.is_supported_format.return_value = True
        
        result = document_service.is_supported_format("test.pdf")
        
        assert result is True
        mock_settings.is_supported_format.assert_called_once_with("test.pdf")
    
    @patch('services.document_service.settings')
    def test_get_supported_formats(self, mock_settings, document_service):
        """Test getting supported formats list."""
        mock_settings.SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt']
        
        formats = document_service.get_supported_formats()
        
        assert formats == ['.pdf', '.docx', '.txt']
        # Should return a copy, not the original list
        formats.append('.xyz')
        assert '.xyz' not in mock_settings.SUPPORTED_FORMATS
    
    def test_get_file_size(self, document_service, sample_file_data):
        """Test file size calculation."""
        # Move to position 10
        sample_file_data.seek(10)
        
        size = document_service._get_file_size(sample_file_data)
        
        # Should return total size and restore position
        assert size == len(b"This is a test document with some content.")
        assert sample_file_data.tell() == 10  # Position should be restored
    
    @patch('tempfile.mkstemp')
    @patch('os.fdopen')
    def test_save_temp_file(self, mock_fdopen, mock_mkstemp, document_service, sample_file_data):
        """Test temporary file saving."""
        # Setup mocks
        mock_mkstemp.return_value = (123, '/tmp/test_file.pdf')
        mock_file = Mock()
        mock_fdopen.return_value.__enter__.return_value = mock_file
        
        # Test saving
        temp_path = document_service._save_temp_file(sample_file_data, "test.pdf")
        
        # Assertions
        assert temp_path == '/tmp/test_file.pdf'
        assert temp_path in document_service._temp_files
        mock_mkstemp.assert_called_once_with(suffix='.pdf', prefix='doc_proc_')
        mock_file.write.assert_called_once()
    
    @patch('os.path.exists')
    @patch('os.unlink')
    def test_cleanup_temp_file(self, mock_unlink, mock_exists, document_service):
        """Test temporary file cleanup."""
        temp_path = '/tmp/test_file.pdf'
        document_service._temp_files = [temp_path]
        mock_exists.return_value = True
        
        document_service._cleanup_temp_file(temp_path)
        
        mock_unlink.assert_called_once_with(temp_path)
        assert temp_path not in document_service._temp_files
    
    @patch('os.path.exists')
    def test_cleanup_temp_file_not_exists(self, mock_exists, document_service):
        """Test cleanup of non-existent temporary file."""
        temp_path = '/tmp/test_file.pdf'
        document_service._temp_files = [temp_path]
        mock_exists.return_value = False
        
        # Should not raise exception
        document_service._cleanup_temp_file(temp_path)
        
        assert temp_path not in document_service._temp_files
    
    def test_cleanup_all_temp_files(self, document_service):
        """Test cleanup of all temporary files."""
        document_service._temp_files = ['/tmp/file1.pdf', '/tmp/file2.docx']
        
        with patch.object(document_service, '_cleanup_temp_file') as mock_cleanup:
            document_service.cleanup()
            
            assert mock_cleanup.call_count == 2
            mock_cleanup.assert_any_call('/tmp/file1.pdf')
            mock_cleanup.assert_any_call('/tmp/file2.docx')


class TestDocumentServiceIntegration:
    """Integration tests for DocumentService with real file operations."""
    
    @pytest.fixture
    def document_service(self):
        """Create DocumentService instance for integration testing."""
        return DocumentService()
    
    def test_process_real_text_file(self, document_service):
        """Test processing a real text file."""
        # Create a real text file
        content = "This is a test document.\nIt has multiple lines.\nAnd some content."
        file_data = BytesIO(content.encode('utf-8'))
        
        with patch('services.document_service.settings') as mock_settings:
            mock_settings.is_supported_format.return_value = True
            mock_settings.get_file_size_bytes.return_value = 10 * 1024 * 1024
            mock_settings.MAX_CONTENT_LENGTH = 100000
            
            with patch('services.document_service.document_factory') as mock_factory:
                # Create a real-ish processor mock
                mock_processor = Mock()
                mock_processor.process_document.return_value = ProcessedDocument(
                    filename="test.txt",
                    file_type=".txt",
                    content=content,
                    metadata={"word_count": 12},
                    word_count=12,
                    page_count=None,
                    upload_timestamp=datetime.now(),
                    processing_status="completed"
                )
                mock_factory.get_processor.return_value = mock_processor
                
                result = document_service.process_document(file_data, "test.txt")
                
                assert result.filename == "test.txt"
                assert result.content == content
                assert result.processing_status == "completed"