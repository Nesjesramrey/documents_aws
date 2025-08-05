"""
Unit tests for error handling utilities.
"""

import pytest
import logging
from unittest.mock import Mock, patch
from utils.error_handler import (
    ErrorHandler, 
    ErrorType, 
    DocumentProcessingError, 
    FileUploadError, 
    ProcessingError, 
    AIServiceError
)


class TestErrorTypes:
    """Test error type enumeration."""
    
    def test_error_type_values(self):
        """Test that error types have correct values."""
        assert ErrorType.UPLOAD_ERROR.value == "upload_error"
        assert ErrorType.PROCESSING_ERROR.value == "processing_error"
        assert ErrorType.AI_ERROR.value == "ai_error"
        assert ErrorType.SYSTEM_ERROR.value == "system_error"
        assert ErrorType.VALIDATION_ERROR.value == "validation_error"


class TestCustomExceptions:
    """Test custom exception classes."""
    
    def test_document_processing_error_base(self):
        """Test base DocumentProcessingError exception."""
        error = DocumentProcessingError(
            "Test error", 
            ErrorType.SYSTEM_ERROR, 
            {"key": "value"}
        )
        
        assert str(error) == "Test error"
        assert error.error_type == ErrorType.SYSTEM_ERROR
        assert error.details == {"key": "value"}
    
    def test_file_upload_error(self):
        """Test FileUploadError exception."""
        error = FileUploadError("Upload failed", {"filename": "test.pdf"})
        
        assert str(error) == "Upload failed"
        assert error.error_type == ErrorType.UPLOAD_ERROR
        assert error.details == {"filename": "test.pdf"}
    
    def test_processing_error(self):
        """Test ProcessingError exception."""
        error = ProcessingError("Processing failed", {"step": "extraction"})
        
        assert str(error) == "Processing failed"
        assert error.error_type == ErrorType.PROCESSING_ERROR
        assert error.details == {"step": "extraction"}
    
    def test_ai_service_error(self):
        """Test AIServiceError exception."""
        error = AIServiceError("AI failed", {"model": "gpt-3.5"})
        
        assert str(error) == "AI failed"
        assert error.error_type == ErrorType.AI_ERROR
        assert error.details == {"model": "gpt-3.5"}


class TestErrorHandler:
    """Test ErrorHandler class."""
    
    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger."""
        return Mock(spec=logging.Logger)
    
    @pytest.fixture
    def error_handler(self, mock_logger):
        """Create ErrorHandler instance with mock logger."""
        return ErrorHandler(mock_logger)
    
    def test_init_with_logger(self, mock_logger):
        """Test ErrorHandler initialization with logger."""
        handler = ErrorHandler(mock_logger)
        assert handler.logger == mock_logger
    
    def test_init_without_logger(self):
        """Test ErrorHandler initialization without logger."""
        with patch('utils.error_handler.logging.getLogger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            handler = ErrorHandler()
            assert handler.logger == mock_logger
            mock_get_logger.assert_called_once()
    
    def test_handle_upload_error_custom_exception(self, error_handler, mock_logger):
        """Test handling custom FileUploadError."""
        error = FileUploadError("Custom upload error")
        context = {"filename": "test.pdf"}
        
        result = error_handler.handle_upload_error(error, context)
        
        assert result == "Custom upload error"
        mock_logger.error.assert_called_once()
    
    def test_handle_upload_error_size_error(self, error_handler, mock_logger):
        """Test handling file size error."""
        error = Exception("File size exceeds limit")
        
        result = error_handler.handle_upload_error(error)
        
        assert "File size exceeds the maximum limit" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_upload_error_format_error(self, error_handler, mock_logger):
        """Test handling file format error."""
        error = Exception("Unsupported file format")
        
        result = error_handler.handle_upload_error(error)
        
        assert "Unsupported file format" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_upload_error_generic(self, error_handler, mock_logger):
        """Test handling generic upload error."""
        error = Exception("Generic error")
        
        result = error_handler.handle_upload_error(error)
        
        assert "An error occurred while uploading" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_processing_error_custom_exception(self, error_handler, mock_logger):
        """Test handling custom ProcessingError."""
        error = ProcessingError("Custom processing error")
        
        result = error_handler.handle_processing_error(error)
        
        assert result == "Custom processing error"
        mock_logger.error.assert_called_once()
    
    def test_handle_processing_error_corrupt_file(self, error_handler, mock_logger):
        """Test handling corrupt file error."""
        error = Exception("File is corrupt and cannot be read")
        
        result = error_handler.handle_processing_error(error)
        
        assert "document appears to be corrupted" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_processing_error_password_protected(self, error_handler, mock_logger):
        """Test handling password-protected file error."""
        error = Exception("Document is password protected")
        
        result = error_handler.handle_processing_error(error)
        
        assert "password-protected" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_processing_error_generic(self, error_handler, mock_logger):
        """Test handling generic processing error."""
        error = Exception("Generic processing error")
        
        result = error_handler.handle_processing_error(error)
        
        assert "An error occurred while processing" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_ai_error_custom_exception(self, error_handler, mock_logger):
        """Test handling custom AIServiceError."""
        error = AIServiceError("Custom AI error")
        
        result = error_handler.handle_ai_error(error)
        
        assert result == "Custom AI error"
        mock_logger.error.assert_called_once()
    
    def test_handle_ai_error_api_key(self, error_handler, mock_logger):
        """Test handling API key error."""
        error = Exception("Invalid API key provided")
        
        result = error_handler.handle_ai_error(error)
        
        assert "API key settings" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_ai_error_rate_limit(self, error_handler, mock_logger):
        """Test handling rate limit error."""
        error = Exception("Rate limit exceeded")
        
        result = error_handler.handle_ai_error(error)
        
        assert "rate limit exceeded" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_ai_error_timeout(self, error_handler, mock_logger):
        """Test handling timeout error."""
        error = Exception("Request timeout occurred")
        
        result = error_handler.handle_ai_error(error)
        
        assert "request timed out" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_ai_error_generic(self, error_handler, mock_logger):
        """Test handling generic AI error."""
        error = Exception("Generic AI error")
        
        result = error_handler.handle_ai_error(error)
        
        assert "An error occurred with the AI service" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_system_error_memory(self, error_handler, mock_logger):
        """Test handling memory error."""
        error = Exception("Out of memory")
        
        result = error_handler.handle_system_error(error)
        
        assert "System memory error" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_system_error_disk_space(self, error_handler, mock_logger):
        """Test handling disk space error."""
        error = Exception("No disk space available")
        
        result = error_handler.handle_system_error(error)
        
        assert "Insufficient disk space" in result
        mock_logger.error.assert_called_once()
    
    def test_handle_system_error_generic(self, error_handler, mock_logger):
        """Test handling generic system error."""
        error = Exception("Generic system error")
        
        result = error_handler.handle_system_error(error)
        
        assert "A system error occurred" in result
        mock_logger.error.assert_called_once()
    
    @patch('utils.error_handler.traceback.format_exc')
    def test_log_error(self, mock_traceback, error_handler, mock_logger):
        """Test error logging functionality."""
        mock_traceback.return_value = "Mock traceback"
        error = Exception("Test error")
        context = {"key": "value"}
        
        error_handler.log_error(error, context)
        
        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args
        
        # Check the log message
        assert "Error occurred: Exception - Test error" in call_args[0][0]
        
        # Check the extra data
        extra_data = call_args[1]['extra']
        assert extra_data['error_message'] == "Test error"
        assert extra_data['error_type'] == "Exception"
        assert extra_data['traceback'] == "Mock traceback"
        assert extra_data['context'] == context
    
    def test_create_user_message_file_upload_error(self, error_handler):
        """Test creating user message for FileUploadError."""
        error = FileUploadError("Upload failed")
        
        with patch.object(error_handler, 'handle_upload_error') as mock_handle:
            mock_handle.return_value = "Upload error message"
            
            result = error_handler.create_user_message(error, {"test": "context"})
            
            assert result == "Upload error message"
            mock_handle.assert_called_once_with(error, {"test": "context"})
    
    def test_create_user_message_processing_error(self, error_handler):
        """Test creating user message for ProcessingError."""
        error = ProcessingError("Processing failed")
        
        with patch.object(error_handler, 'handle_processing_error') as mock_handle:
            mock_handle.return_value = "Processing error message"
            
            result = error_handler.create_user_message(error)
            
            assert result == "Processing error message"
            mock_handle.assert_called_once_with(error, None)
    
    def test_create_user_message_ai_service_error(self, error_handler):
        """Test creating user message for AIServiceError."""
        error = AIServiceError("AI failed")
        
        with patch.object(error_handler, 'handle_ai_error') as mock_handle:
            mock_handle.return_value = "AI error message"
            
            result = error_handler.create_user_message(error)
            
            assert result == "AI error message"
            mock_handle.assert_called_once_with(error, None)
    
    def test_create_user_message_system_error(self, error_handler):
        """Test creating user message for system error."""
        error = Exception("System error")
        
        with patch.object(error_handler, 'handle_system_error') as mock_handle:
            mock_handle.return_value = "System error message"
            
            result = error_handler.create_user_message(error)
            
            assert result == "System error message"
            mock_handle.assert_called_once_with(error, None)


class TestErrorHandlerIntegration:
    """Integration tests for error handler."""
    
    def test_error_handler_with_context(self):
        """Test error handler with various context scenarios."""
        handler = ErrorHandler()
        
        # Test with different error types and contexts
        test_cases = [
            (FileUploadError("File too large"), {"filename": "test.pdf"}, "upload"),
            (ProcessingError("Extraction failed"), {"step": "text_extraction"}, "processing"),
            (AIServiceError("Model unavailable"), {"model": "gpt-4"}, "ai"),
            (Exception("Memory error"), {"operation": "document_load"}, "system")
        ]
        
        for error, context, expected_type in test_cases:
            message = handler.create_user_message(error, context)
            
            # Verify message is user-friendly (not technical)
            assert len(message) > 0
            assert not message.startswith("Traceback")
            assert "Exception" not in message or "error" in message.lower()
    
    def test_error_recovery_suggestions(self):
        """Test that error messages include recovery suggestions."""
        handler = ErrorHandler()
        
        # Test specific error scenarios that should include suggestions
        size_error = Exception("File size exceeds limit")
        size_message = handler.handle_upload_error(size_error)
        assert "smaller file" in size_message
        
        format_error = Exception("Unsupported file format")
        format_message = handler.handle_upload_error(format_error)
        assert "PDF, DOCX, or TXT" in format_message
        
        api_error = Exception("Invalid API key")
        api_message = handler.handle_ai_error(api_error)
        assert "API key settings" in api_message
        
        rate_error = Exception("Rate limit exceeded")
        rate_message = handler.handle_ai_error(rate_error)
        assert "few minutes" in rate_message