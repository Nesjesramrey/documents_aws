"""
Unit tests for document processor factory.
"""
import pytest
from processors.document_factory import DocumentProcessorFactory, document_factory
from processors.base_processor import BaseProcessor, ProcessingError


class MockPDFProcessor(BaseProcessor):
    """Mock PDF processor for testing."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.pdf']
    
    def extract_text(self, file_path: str) -> str:
        return "PDF text content"
    
    def extract_metadata(self, file_path: str) -> dict:
        return {'page_count': 5}


class MockDOCXProcessor(BaseProcessor):
    """Mock DOCX processor for testing."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.docx']
    
    def extract_text(self, file_path: str) -> str:
        return "DOCX text content"
    
    def extract_metadata(self, file_path: str) -> dict:
        return {'page_count': 3}


class TestDocumentProcessorFactory:
    """Test cases for DocumentProcessorFactory."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.factory = DocumentProcessorFactory()
    
    def test_register_processor(self):
        """Test registering a processor for a file extension."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        
        assert '.pdf' in self.factory._processors
        assert self.factory._processors['.pdf'] == MockPDFProcessor
    
    def test_register_processor_case_insensitive(self):
        """Test that processor registration is case insensitive."""
        self.factory.register_processor('.PDF', MockPDFProcessor)
        
        assert '.pdf' in self.factory._processors
        assert '.PDF' not in self.factory._processors
    
    def test_get_processor_success(self):
        """Test getting a processor for a registered file type."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        
        processor = self.factory.get_processor('.pdf')
        
        assert isinstance(processor, MockPDFProcessor)
        assert isinstance(processor, BaseProcessor)
    
    def test_get_processor_case_insensitive(self):
        """Test getting a processor with different case."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        
        processor = self.factory.get_processor('.PDF')
        
        assert isinstance(processor, MockPDFProcessor)
    
    def test_get_processor_unsupported_type(self):
        """Test getting a processor for unsupported file type."""
        with pytest.raises(ProcessingError) as exc_info:
            self.factory.get_processor('.xyz')
        
        assert "No processor available for file type: .xyz" in str(exc_info.value)
    
    def test_get_supported_extensions_empty(self):
        """Test getting supported extensions when none are registered."""
        extensions = self.factory.get_supported_extensions()
        
        assert extensions == []
    
    def test_get_supported_extensions_with_processors(self):
        """Test getting supported extensions with registered processors."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        self.factory.register_processor('.docx', MockDOCXProcessor)
        
        extensions = self.factory.get_supported_extensions()
        
        assert '.pdf' in extensions
        assert '.docx' in extensions
        assert len(extensions) == 2
    
    def test_is_supported_true(self):
        """Test checking if a file extension is supported (true case)."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        
        assert self.factory.is_supported('.pdf') is True
        assert self.factory.is_supported('.PDF') is True  # Case insensitive
    
    def test_is_supported_false(self):
        """Test checking if a file extension is supported (false case)."""
        assert self.factory.is_supported('.xyz') is False
    
    def test_multiple_processors_registration(self):
        """Test registering multiple processors."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        self.factory.register_processor('.docx', MockDOCXProcessor)
        
        pdf_processor = self.factory.get_processor('.pdf')
        docx_processor = self.factory.get_processor('.docx')
        
        assert isinstance(pdf_processor, MockPDFProcessor)
        assert isinstance(docx_processor, MockDOCXProcessor)
        assert pdf_processor is not docx_processor
    
    def test_processor_override(self):
        """Test that registering a processor for the same extension overrides the previous one."""
        self.factory.register_processor('.pdf', MockPDFProcessor)
        self.factory.register_processor('.pdf', MockDOCXProcessor)  # Override
        
        processor = self.factory.get_processor('.pdf')
        
        assert isinstance(processor, MockDOCXProcessor)
        assert not isinstance(processor, MockPDFProcessor)


class TestGlobalDocumentFactory:
    """Test cases for the global document factory instance."""
    
    def test_global_factory_exists(self):
        """Test that global document factory instance exists."""
        assert document_factory is not None
        assert isinstance(document_factory, DocumentProcessorFactory)
    
    def test_global_factory_functionality(self):
        """Test that global factory works correctly."""
        # Clean up any existing registrations
        document_factory._processors.clear()
        
        document_factory.register_processor('.test', MockPDFProcessor)
        
        assert document_factory.is_supported('.test')
        processor = document_factory.get_processor('.test')
        assert isinstance(processor, MockPDFProcessor)
        
        # Clean up
        document_factory._processors.clear()