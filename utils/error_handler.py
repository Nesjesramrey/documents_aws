"""Error handling utilities for the document processing application."""

import logging
import traceback
from typing import Dict, Any, Optional
from enum import Enum


class ErrorType(Enum):
    """Enumeration of error types in the application."""
    UPLOAD_ERROR = "upload_error"
    PROCESSING_ERROR = "processing_error"
    AI_ERROR = "ai_error"
    SYSTEM_ERROR = "system_error"
    VALIDATION_ERROR = "validation_error"


class DocumentProcessingError(Exception):
    """Base exception class for document processing errors."""
    
    def __init__(self, message: str, error_type: ErrorType, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.error_type = error_type
        self.details = details or {}


class FileUploadError(DocumentProcessingError):
    """Exception raised for file upload related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.UPLOAD_ERROR, details)


class ProcessingError(DocumentProcessingError):
    """Exception raised for document processing errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.PROCESSING_ERROR, details)


class AIServiceError(DocumentProcessingError):
    """Exception raised for AI service related errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, ErrorType.AI_ERROR, details)


class ErrorHandler:
    """Centralized error handling and logging utility."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
    
    def handle_upload_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Handle file upload errors and return user-friendly message."""
        context = context or {}
        
        if isinstance(error, FileUploadError):
            message = str(error)
        elif "size" in str(error).lower():
            message = "File size exceeds the maximum limit of 10MB. Please upload a smaller file."
        elif "format" in str(error).lower() or "type" in str(error).lower():
            message = "Unsupported file format. Please upload a PDF, DOCX, or TXT file."
        else:
            message = "An error occurred while uploading the file. Please try again."
        
        self.log_error(error, {**context, "error_type": "upload"})
        return message
    
    def handle_processing_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Handle document processing errors and return user-friendly message."""
        context = context or {}
        
        if isinstance(error, ProcessingError):
            message = str(error)
        elif "corrupt" in str(error).lower():
            message = "The document appears to be corrupted. Please try uploading a different file."
        elif "password" in str(error).lower() or "encrypted" in str(error).lower():
            message = "This document is password-protected. Please upload an unprotected version."
        else:
            message = "An error occurred while processing the document. Please try again."
        
        self.log_error(error, {**context, "error_type": "processing"})
        return message
    
    def handle_ai_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Handle AI service errors and return user-friendly message."""
        context = context or {}
        
        if isinstance(error, AIServiceError):
            message = str(error)
        elif "api" in str(error).lower() and "key" in str(error).lower():
            message = "AI service configuration error. Please check your API key settings."
        elif "rate" in str(error).lower() or "quota" in str(error).lower():
            message = "AI service rate limit exceeded. Please try again in a few minutes."
        elif "timeout" in str(error).lower():
            message = "AI service request timed out. Please try again."
        else:
            message = "An error occurred with the AI service. Please try again."
        
        self.log_error(error, {**context, "error_type": "ai"})
        return message
    
    def handle_system_error(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Handle system-level errors and return user-friendly message."""
        context = context or {}
        
        if "memory" in str(error).lower():
            message = "System memory error. Please try uploading a smaller document."
        elif "disk" in str(error).lower() or "space" in str(error).lower():
            message = "Insufficient disk space. Please contact the administrator."
        else:
            message = "A system error occurred. Please try again or contact support."
        
        self.log_error(error, {**context, "error_type": "system"})
        return message
    
    def log_error(self, error: Exception, context: Dict[str, Any]) -> None:
        """Log error details with context information."""
        error_info = {
            "error_message": str(error),
            "error_type": type(error).__name__,
            "traceback": traceback.format_exc(),
            "context": context
        }
        
        self.logger.error(
            f"Error occurred: {error_info['error_type']} - {error_info['error_message']}",
            extra=error_info
        )
    
    def create_user_message(self, error: Exception, context: Optional[Dict[str, Any]] = None) -> str:
        """Create a user-friendly error message based on error type."""
        if isinstance(error, FileUploadError):
            return self.handle_upload_error(error, context)
        elif isinstance(error, ProcessingError):
            return self.handle_processing_error(error, context)
        elif isinstance(error, AIServiceError):
            return self.handle_ai_error(error, context)
        else:
            return self.handle_system_error(error, context)