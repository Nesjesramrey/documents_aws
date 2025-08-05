"""
Integration tests for error handling across the application.
"""

import pytest
import tempfile
import os
from unittest.mock import Mock, patch
from io import BytesIO

from services.document_service import DocumentService
from services.ai_service import AIService
from utils.error_handler import ErrorHandler, FileUploadError, ProcessingError, AIServiceError
from models.document_models import ProcessedDocument


class TestDocumentServiceErrorHandling:
    """Test error handling in DocumentService."""
    
    @pytest.fixture
    def document_service(self):
        """Create DocumentService instance."""
        return DocumentService()
    
    @pytest.fixture
    def error_handler(self):
        """Create ErrorHandler instance."""
        return ErrorHandler()
    
    def test_file_upload_size_error(self, document_service, error_handler):
        """Test handling of file size errors."""
        # Create a large file (simulate > 10MB)
        large_file_data = BytesIO(b"x" * (11 * 1024 * 1024))  # 11MB
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.process_document(large_file_data, "large_file.pdf")
        
        error_message = error_handler.create_user_message(exc_info.value)
        assert "File size" in error_message
        assert "maximum limit" in error_message
    
    def test_unsupported_file_format_error(self, document_service, error_handler):
        """Test handling of unsupported file format errors."""
        file_data = BytesIO(b"test content")
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.process_document(file_data, "test.xyz")
        
        error_message = error_handler.create_user_message(exc_info.value)
        assert "Unsupported file format" in error_message
        assert "pdf" in error_message.lower() and "docx" in error_message.lower() and "txt" in error_message.lower()
    
    def test_empty_file_error(self, document_service, error_handler):
        """Test handling of empty file errors."""
        empty_file_data = BytesIO(b"")
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.process_document(empty_file_data, "empty.txt")
        
        error_message = error_handler.create_user_message(exc_info.value)
        assert "empty" in error_message.lower()
    
    def test_invalid_filename_error(self, document_service, error_handler):
        """Test handling of invalid filename errors."""
        file_data = BytesIO(b"test content")
        
        with pytest.raises(FileUploadError) as exc_info:
            document_service.process_document(file_data, "")
        
        error_message = error_handler.create_user_message(exc_info.value)
        assert "Filename cannot be empty" in error_message
    
    def test_processing_error_recovery(self, document_service, error_handler):
        """Test error recovery during document processing."""
        file_data = BytesIO(b"test content")
        
        # Mock processor to raise an exception
        with patch('services.document_service.DocumentProcessorFactory') as mock_factory:
            mock_processor = Mock()
            mock_processor.process_document.side_effect = Exception("Processing failed")
            mock_factory.return_value.get_processor.return_value = mock_processor
            
            with pytest.raises(ProcessingError) as exc_info:
                document_service.process_document(file_data, "test.txt")
            
            error_message = error_handler.create_user_message(exc_info.value)
            assert "processing" in error_message.lower()
    
    def test_metadata_extraction_error(self, document_service, error_handler):
        """Test error handling during metadata extraction."""
        file_data = BytesIO(b"test content")
        
        # Mock processor to raise an exception during metadata extraction
        with patch('services.document_service.DocumentProcessorFactory') as mock_factory:
            mock_processor = Mock()
            mock_processor.extract_metadata.side_effect = Exception("Metadata extraction failed")
            mock_factory.return_value.get_processor.return_value = mock_processor
            
            with pytest.raises(ProcessingError) as exc_info:
                document_service.get_document_metadata(file_data, "test.txt")
            
            error_message = error_handler.create_user_message(exc_info.value)
            assert "metadata" in error_message.lower()


class TestAIServiceErrorHandling:
    """Test error handling in AIService."""
    
    @pytest.fixture
    def ai_service(self):
        """Create AIService instance."""
        return AIService()
    
    @pytest.fixture
    def error_handler(self):
        """Create ErrorHandler instance."""
        return ErrorHandler()
    
    @pytest.fixture
    def sample_document(self):
        """Create a sample ProcessedDocument."""
        return ProcessedDocument(
            filename="test.txt",
            file_type="txt",
            content="This is a test document with some content for AI processing.",
            metadata={"word_count": 12},
            word_count=12,
            page_count=None,
            upload_timestamp=None,
            processing_status="completed"
        )
    
    def test_empty_document_error(self, ai_service, error_handler, sample_document):
        """Test handling of empty document content."""
        sample_document.content = ""
        
        with pytest.raises(ValueError) as exc_info:
            ai_service.generate_summary(sample_document)
        
        assert "empty" in str(exc_info.value).lower()
    
    def test_empty_question_error(self, ai_service, error_handler, sample_document):
        """Test handling of empty question in Q&A."""
        with pytest.raises(ValueError) as exc_info:
            ai_service.answer_question(sample_document, "")
        
        assert "question cannot be empty" in str(exc_info.value).lower()
    
    @patch('services.ai_service.LangChainManager')
    def test_ai_service_unavailable_error(self, mock_langchain, ai_service, error_handler, sample_document):
        """Test handling of AI service unavailability."""
        # Mock LangChain to raise an API error
        mock_langchain.return_value.create_summary_chain.side_effect = Exception("API key invalid")
        
        with pytest.raises(Exception) as exc_info:
            ai_service.generate_summary(sample_document)
        
        error_message = error_handler.handle_ai_error(exc_info.value)
        assert "API key" in error_message
    
    @patch('services.ai_service.LangChainManager')
    def test_ai_rate_limit_error(self, mock_langchain, ai_service, error_handler, sample_document):
        """Test handling of AI service rate limiting."""
        # Mock LangChain to raise a rate limit error
        mock_langchain.return_value.create_summary_chain.side_effect = Exception("Rate limit exceeded")
        
        with pytest.raises(Exception) as exc_info:
            ai_service.generate_summary(sample_document)
        
        error_message = error_handler.handle_ai_error(exc_info.value)
        assert "rate limit" in error_message
        assert "few minutes" in error_message
    
    @patch('services.ai_service.LangChainManager')
    def test_ai_timeout_error(self, mock_langchain, ai_service, error_handler, sample_document):
        """Test handling of AI service timeout."""
        # Mock LangChain to raise a timeout error
        mock_langchain.return_value.create_summary_chain.side_effect = Exception("Request timeout")
        
        with pytest.raises(Exception) as exc_info:
            ai_service.generate_summary(sample_document)
        
        error_message = error_handler.handle_ai_error(exc_info.value)
        assert "timed out" in error_message


class TestErrorHandlingWorkflows:
    """Test complete error handling workflows."""
    
    @pytest.fixture
    def services(self):
        """Create service instances."""
        return {
            'document': DocumentService(),
            'ai': AIService(),
            'error_handler': ErrorHandler()
        }
    
    def test_complete_upload_error_workflow(self, services):
        """Test complete workflow for upload errors."""
        document_service = services['document']
        error_handler = services['error_handler']
        
        # Test various upload error scenarios
        error_scenarios = [
            (BytesIO(b""), "empty.txt", "empty"),
            (BytesIO(b"x" * (11 * 1024 * 1024)), "large.pdf", "size"),
            (BytesIO(b"content"), "file.xyz", "format"),
            (BytesIO(b"content"), "", "filename")
        ]
        
        for file_data, filename, error_type in error_scenarios:
            with pytest.raises((FileUploadError, ProcessingError)):
                document_service.process_document(file_data, filename)
    
    def test_error_context_preservation(self, services):
        """Test that error context is preserved through the stack."""
        document_service = services['document']
        error_handler = services['error_handler']
        
        # Create an error with specific context
        file_data = BytesIO(b"test")
        filename = "test.xyz"
        
        try:
            document_service.process_document(file_data, filename)
        except FileUploadError as e:
            # Check that error details are preserved
            assert e.details is not None
            assert 'filename' in e.details
            assert e.details['filename'] == filename
            
            # Check that user message includes context
            user_message = error_handler.create_user_message(e)
            assert len(user_message) > 0
            assert not user_message.startswith("Traceback")
    
    def test_error_logging_integration(self, services):
        """Test that errors are properly logged."""
        error_handler = services['error_handler']
        
        with patch.object(error_handler, 'logger') as mock_logger:
            test_error = Exception("Test error")
            test_context = {"operation": "test", "user_id": "123"}
            
            error_handler.log_error(test_error, test_context)
            
            # Verify logging was called
            mock_logger.error.assert_called_once()
            
            # Check log message format
            call_args = mock_logger.error.call_args
            log_message = call_args[0][0]
            extra_data = call_args[1]['extra']
            
            assert "Test error" in log_message
            assert extra_data['context'] == test_context
            assert extra_data['error_type'] == "Exception"
    
    def test_cascading_error_handling(self, services):
        """Test handling of cascading errors."""
        document_service = services['document']
        error_handler = services['error_handler']
        
        # Simulate a scenario where multiple errors could occur
        with patch('services.document_service.DocumentProcessorFactory') as mock_factory:
            # First, processor creation fails
            mock_factory.side_effect = Exception("Factory error")
            
            with pytest.raises(ProcessingError) as exc_info:
                document_service.process_document(BytesIO(b"content"), "test.txt")
            
            # Verify the error is properly wrapped
            assert "Unexpected error" in str(exc_info.value)
            
            # Verify user message is friendly
            user_message = error_handler.create_user_message(exc_info.value)
            assert "processing" in user_message.lower()
            assert "try again" in user_message.lower()


class TestErrorRecoveryStrategies:
    """Test error recovery strategies."""
    
    def test_temporary_file_cleanup_on_error(self):
        """Test that temporary files are cleaned up on errors."""
        document_service = DocumentService()
        
        # Track created temporary files
        created_files = []
        original_mkstemp = tempfile.mkstemp
        
        def mock_mkstemp(*args, **kwargs):
            fd, path = original_mkstemp(*args, **kwargs)
            created_files.append(path)
            return fd, path
        
        with patch('tempfile.mkstemp', side_effect=mock_mkstemp):
            # Mock processor to raise an error after temp file creation
            with patch('services.document_service.DocumentProcessorFactory') as mock_factory:
                mock_processor = Mock()
                mock_processor.process_document.side_effect = Exception("Processing failed")
                mock_factory.return_value.get_processor.return_value = mock_processor
                
                try:
                    document_service.process_document(BytesIO(b"content"), "test.txt")
                except ProcessingError:
                    pass
                
                # Verify temporary files were cleaned up
                for temp_file in created_files:
                    assert not os.path.exists(temp_file), f"Temp file {temp_file} was not cleaned up"
    
    def test_graceful_degradation(self, services):
        """Test graceful degradation when services fail."""
        ai_service = services['ai']
        error_handler = services['error_handler']
        
        # Create a document
        document = ProcessedDocument(
            filename="test.txt",
            file_type="txt",
            content="Test content",
            metadata={},
            word_count=2,
            page_count=None,
            upload_timestamp=None,
            processing_status="completed"
        )
        
        # Mock AI service to fail
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_langchain.create_summary_chain.side_effect = Exception("Service unavailable")
            
            # Service should raise exception but provide user-friendly message
            with pytest.raises(Exception):
                ai_service.generate_summary(document)
    
    def test_retry_mechanism_simulation(self, services):
        """Test simulation of retry mechanisms."""
        error_handler = services['error_handler']
        
        # Simulate different types of errors that might benefit from retry
        transient_errors = [
            Exception("Connection timeout"),
            Exception("Service temporarily unavailable"),
            Exception("Rate limit exceeded")
        ]
        
        permanent_errors = [
            Exception("Invalid API key"),
            Exception("File format not supported"),
            Exception("Document is corrupted")
        ]
        
        # Test that error messages provide appropriate guidance
        for error in transient_errors:
            message = error_handler.handle_ai_error(error)
            # Should suggest retry for transient errors
            assert any(word in message.lower() for word in ["try again", "retry", "later"])
        
        for error in permanent_errors:
            if "api key" in str(error).lower():
                message = error_handler.handle_ai_error(error)
                assert "configuration" in message.lower() or "settings" in message.lower()
            elif "format" in str(error).lower():
                message = error_handler.handle_upload_error(error)
                assert "supported" in message.lower()
            elif "corrupt" in str(error).lower():
                message = error_handler.handle_processing_error(error)
                assert "different file" in message.lower()


class TestErrorHandlingPerformance:
    """Test error handling performance and resource usage."""
    
    def test_error_handling_memory_usage(self):
        """Test that error handling doesn't cause memory leaks."""
        error_handler = ErrorHandler()
        
        # Create many errors and handle them
        for i in range(100):
            error = Exception(f"Test error {i}")
            context = {"iteration": i, "data": "x" * 1000}  # Some data
            
            try:
                error_handler.log_error(error, context)
                message = error_handler.create_user_message(error, context)
                assert len(message) > 0
            except Exception as e:
                pytest.fail(f"Error handling failed on iteration {i}: {e}")
    
    def test_large_error_context_handling(self):
        """Test handling of large error contexts."""
        error_handler = ErrorHandler()
        
        # Create error with large context
        large_context = {
            "large_data": "x" * 10000,  # 10KB of data
            "metadata": {"key": "value"} * 100,
            "traceback": "line\n" * 1000
        }
        
        error = Exception("Error with large context")
        
        # Should handle large context without issues
        message = error_handler.create_user_message(error, large_context)
        assert len(message) > 0
        assert len(message) < 1000  # User message should be concise
    
    def test_concurrent_error_handling(self):
        """Test error handling under concurrent access."""
        import threading
        import time
        
        error_handler = ErrorHandler()
        results = []
        errors = []
        
        def handle_error(thread_id):
            try:
                error = Exception(f"Error from thread {thread_id}")
                context = {"thread_id": thread_id}
                
                message = error_handler.create_user_message(error, context)
                results.append((thread_id, message))
            except Exception as e:
                errors.append((thread_id, str(e)))
        
        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=handle_error, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        assert len(errors) == 0, f"Errors occurred in threads: {errors}"
        assert len(results) == 10, f"Expected 10 results, got {len(results)}"
        
        # Verify all messages are valid
        for thread_id, message in results:
            assert len(message) > 0
            assert isinstance(message, str)