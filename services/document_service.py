"""
Document service layer for orchestrating document processing operations.
"""
import os
import tempfile
from typing import Dict, Any, Optional, BinaryIO
from pathlib import Path
import logging

from models.document_models import ProcessedDocument
from processors.document_factory import document_factory
from processors.base_processor import ProcessingError
from config.settings import settings
from utils.error_handler import ErrorHandler, FileUploadError, ProcessingError
from utils.performance_monitor import performance_monitor
from utils.session_optimizer import session_optimizer


class DocumentService:
    """Service class that orchestrates document processing operations."""
    
    def __init__(self, error_handler: Optional[ErrorHandler] = None):
        """
        Initialize the document service.
        
        Args:
            error_handler: Optional error handler instance
        """
        self.logger = logging.getLogger(__name__)
        self.error_handler = error_handler or ErrorHandler(self.logger)
        self._temp_files = []  # Track temporary files for cleanup
    
    @performance_monitor.time_operation("document_processing")
    def process_document(self, file_data: BinaryIO, filename: str) -> ProcessedDocument:
        """
        Process a document from uploaded file data.
        
        Args:
            file_data: Binary file data stream
            filename: Original filename
            
        Returns:
            ProcessedDocument object with extracted content and metadata
            
        Raises:
            FileUploadError: If file validation fails
            ProcessingError: If document processing fails
        """
        try:
            # Validate the file
            self.validate_file(file_data, filename)
            
            # Save file to temporary location
            temp_file_path = self._save_temp_file(file_data, filename)
            
            try:
                # Get appropriate processor
                file_extension = Path(filename).suffix.lower()
                processor = document_factory.get_processor(file_extension)
                
                # Process the document
                processed_doc = processor.process_document(temp_file_path)
                
                # Validate processing was successful
                if processed_doc.processing_status.startswith('failed'):
                    raise ProcessingError(
                        f"Document processing failed: {processed_doc.processing_status}",
                        details={'filename': filename, 'file_type': file_extension}
                    )
                
                self.logger.info(f"Successfully processed document: {filename}")
                
                # Optimize document storage if it's large
                session_optimizer.optimize_document_storage(processed_doc)
                
                return processed_doc
                
            finally:
                # Clean up temporary file
                self._cleanup_temp_file(temp_file_path)
                
        except (FileUploadError, ProcessingError):
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error processing document {filename}: {str(e)}")
            raise ProcessingError(
                f"Unexpected error processing document: {str(e)}",
                details={'filename': filename}
            )
    
    def validate_file(self, file_data: BinaryIO, filename: str) -> None:
        """
        Validate uploaded file for format and size.
        
        Args:
            file_data: Binary file data stream
            filename: Original filename
            
        Raises:
            FileUploadError: If validation fails
        """
        # Validate filename
        if not filename or not filename.strip():
            raise FileUploadError("Filename cannot be empty")
        
        # Validate file extension
        file_extension = Path(filename).suffix.lower()
        if not file_extension:
            raise FileUploadError("File must have an extension")
        
        if not settings.is_supported_format(filename):
            supported_formats = ', '.join(settings.SUPPORTED_FORMATS)
            raise FileUploadError(
                f"Unsupported file format '{file_extension}'. "
                f"Supported formats: {supported_formats}",
                details={'filename': filename, 'file_extension': file_extension}
            )
        
        # Validate file size
        file_size = self._get_file_size(file_data)
        max_size_bytes = settings.get_file_size_bytes()
        
        if file_size > max_size_bytes:
            max_size_mb = settings.MAX_FILE_SIZE_MB
            actual_size_mb = file_size / (1024 * 1024)
            raise FileUploadError(
                f"File size ({actual_size_mb:.1f}MB) exceeds maximum allowed size ({max_size_mb}MB)",
                details={
                    'filename': filename,
                    'file_size_bytes': file_size,
                    'max_size_bytes': max_size_bytes
                }
            )
        
        # Validate file is not empty
        if file_size == 0:
            raise FileUploadError(
                "File is empty",
                details={'filename': filename}
            )
        
        self.logger.debug(f"File validation passed for {filename} ({file_size} bytes)")
    
    def get_document_metadata(self, file_data: BinaryIO, filename: str) -> Dict[str, Any]:
        """
        Extract metadata from a document without full processing.
        
        Args:
            file_data: Binary file data stream
            filename: Original filename
            
        Returns:
            Dictionary containing document metadata
            
        Raises:
            FileUploadError: If file validation fails
            ProcessingError: If metadata extraction fails
        """
        try:
            # Validate the file first
            self.validate_file(file_data, filename)
            
            # Save file to temporary location
            temp_file_path = self._save_temp_file(file_data, filename)
            
            try:
                # Get appropriate processor
                file_extension = Path(filename).suffix.lower()
                processor = document_factory.get_processor(file_extension)
                
                # Extract metadata
                metadata = processor.extract_metadata(temp_file_path)
                
                # Add file-level metadata
                file_size = os.path.getsize(temp_file_path)
                metadata.update({
                    'filename': filename,
                    'file_type': file_extension,
                    'file_size_bytes': file_size,
                    'file_size_mb': round(file_size / (1024 * 1024), 2)
                })
                
                return metadata
                
            finally:
                # Clean up temporary file
                self._cleanup_temp_file(temp_file_path)
                
        except (FileUploadError, ProcessingError):
            raise
        except Exception as e:
            self.logger.error(f"Error extracting metadata from {filename}: {str(e)}")
            raise ProcessingError(
                f"Failed to extract metadata: {str(e)}",
                details={'filename': filename}
            )
    
    def extract_text(self, file_data: BinaryIO, filename: str) -> str:
        """
        Extract text content from a document.
        
        Args:
            file_data: Binary file data stream
            filename: Original filename
            
        Returns:
            Extracted text content
            
        Raises:
            FileUploadError: If file validation fails
            ProcessingError: If text extraction fails
        """
        try:
            # Validate the file first
            self.validate_file(file_data, filename)
            
            # Save file to temporary location
            temp_file_path = self._save_temp_file(file_data, filename)
            
            try:
                # Get appropriate processor
                file_extension = Path(filename).suffix.lower()
                processor = document_factory.get_processor(file_extension)
                
                # Extract text
                text_content = processor.extract_text(temp_file_path)
                
                # Validate content length
                if len(text_content) > settings.MAX_CONTENT_LENGTH:
                    self.logger.warning(f"Content length ({len(text_content)}) exceeds maximum, truncating")
                    text_content = text_content[:settings.MAX_CONTENT_LENGTH]
                
                return text_content
                
            finally:
                # Clean up temporary file
                self._cleanup_temp_file(temp_file_path)
                
        except (FileUploadError, ProcessingError):
            raise
        except Exception as e:
            self.logger.error(f"Error extracting text from {filename}: {str(e)}")
            raise ProcessingError(
                f"Failed to extract text: {str(e)}",
                details={'filename': filename}
            )
    
    def is_supported_format(self, filename: str) -> bool:
        """
        Check if a file format is supported.
        
        Args:
            filename: Filename to check
            
        Returns:
            True if format is supported, False otherwise
        """
        return settings.is_supported_format(filename)
    
    def get_supported_formats(self) -> list[str]:
        """
        Get list of supported file formats.
        
        Returns:
            List of supported file extensions
        """
        return settings.SUPPORTED_FORMATS.copy()
    
    def _save_temp_file(self, file_data: BinaryIO, filename: str) -> str:
        """
        Save uploaded file data to a temporary file.
        
        Args:
            file_data: Binary file data stream
            filename: Original filename
            
        Returns:
            Path to temporary file
        """
        # Reset file pointer to beginning
        file_data.seek(0)
        
        # Create temporary file with same extension
        file_extension = Path(filename).suffix
        temp_fd, temp_path = tempfile.mkstemp(suffix=file_extension, prefix='doc_proc_')
        
        try:
            # Write file data to temporary file
            with os.fdopen(temp_fd, 'wb') as temp_file:
                temp_file.write(file_data.read())
            
            # Track temporary file for cleanup
            self._temp_files.append(temp_path)
            
            return temp_path
            
        except Exception:
            # Clean up on error
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise
    
    def _cleanup_temp_file(self, temp_path: str) -> None:
        """
        Clean up a temporary file.
        
        Args:
            temp_path: Path to temporary file
        """
        try:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            if temp_path in self._temp_files:
                self._temp_files.remove(temp_path)
        except OSError as e:
            self.logger.warning(f"Failed to clean up temporary file {temp_path}: {str(e)}")
    
    def _get_file_size(self, file_data: BinaryIO) -> int:
        """
        Get the size of file data in bytes.
        
        Args:
            file_data: Binary file data stream
            
        Returns:
            File size in bytes
        """
        # Save current position
        current_pos = file_data.tell()
        
        # Seek to end to get size
        file_data.seek(0, 2)  # Seek to end
        size = file_data.tell()
        
        # Restore original position
        file_data.seek(current_pos)
        
        return size
    
    def cleanup(self) -> None:
        """Clean up any remaining temporary files."""
        for temp_path in self._temp_files.copy():
            self._cleanup_temp_file(temp_path)
    
    def __del__(self):
        """Cleanup temporary files on destruction."""
        self.cleanup()