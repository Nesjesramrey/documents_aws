"""
Base document processor interface for handling different document types.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import os


@dataclass
class ProcessedDocument:
    """Data class representing a processed document."""
    filename: str
    file_type: str
    content: str
    metadata: Dict[str, Any]
    word_count: int
    page_count: Optional[int]
    upload_timestamp: datetime
    processing_status: str


class BaseProcessor(ABC):
    """Abstract base class for document processors."""
    
    def __init__(self):
        self.supported_extensions = []
    
    @abstractmethod
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from the document.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Extracted text content
            
        Raises:
            ProcessingError: If text extraction fails
        """
        pass
    
    @abstractmethod
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from the document.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary containing document metadata
            
        Raises:
            ProcessingError: If metadata extraction fails
        """
        pass
    
    def process_document(self, file_path: str) -> ProcessedDocument:
        """
        Process a document and return a ProcessedDocument object.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            ProcessedDocument object with extracted content and metadata
            
        Raises:
            ProcessingError: If document processing fails
        """
        try:
            # Extract text content
            content = self.extract_text(file_path)
            
            # Extract metadata
            metadata = self.extract_metadata(file_path)
            
            # Calculate word count
            word_count = len(content.split()) if content else 0
            
            # Get file info
            filename = os.path.basename(file_path)
            file_extension = os.path.splitext(filename)[1].lower()
            
            # Create ProcessedDocument
            return ProcessedDocument(
                filename=filename,
                file_type=file_extension,
                content=content,
                metadata=metadata,
                word_count=word_count,
                page_count=metadata.get('page_count'),
                upload_timestamp=datetime.now(),
                processing_status='completed'
            )
            
        except Exception as e:
            # Return failed processing result
            return ProcessedDocument(
                filename=os.path.basename(file_path),
                file_type=os.path.splitext(file_path)[1].lower(),
                content="",
                metadata={},
                word_count=0,
                page_count=None,
                upload_timestamp=datetime.now(),
                processing_status=f'failed: {str(e)}'
            )
    
    def validate_file(self, file_path: str) -> bool:
        """
        Validate if the file can be processed by this processor.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            True if file can be processed, False otherwise
        """
        if not os.path.exists(file_path):
            return False
            
        file_extension = os.path.splitext(file_path)[1].lower()
        return file_extension in self.supported_extensions
    
    def get_file_size(self, file_path: str) -> int:
        """
        Get file size in bytes.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            File size in bytes
        """
        try:
            return os.path.getsize(file_path)
        except OSError:
            return 0


class ProcessingError(Exception):
    """Custom exception for document processing errors."""
    pass