"""
Document processor factory for creating appropriate processors based on file type.
"""
from typing import Dict, Type, Optional
from .base_processor import BaseProcessor, ProcessingError
from config.settings import settings


class DocumentProcessorFactory:
    """Factory class for creating document processors based on file type."""
    
    def __init__(self):
        self._processors: Dict[str, Type[BaseProcessor]] = {}
        self._aws_processors: Dict[str, Type[BaseProcessor]] = {}
    
    def register_processor(self, file_extension: str, processor_class: Type[BaseProcessor]) -> None:
        """
        Register a processor class for a specific file extension.
        
        Args:
            file_extension: File extension (e.g., '.pdf', '.docx')
            processor_class: Processor class to handle this file type
        """
        self._processors[file_extension.lower()] = processor_class
    
    def register_aws_processor(self, file_extension: str, processor_class: Type[BaseProcessor]) -> None:
        """
        Register an AWS processor class for a specific file extension.
        
        Args:
            file_extension: File extension (e.g., '.pdf', '.png', '.jpg')
            processor_class: AWS processor class to handle this file type
        """
        self._aws_processors[file_extension.lower()] = processor_class
    
    def get_processor(self, file_extension: str, prefer_aws: Optional[bool] = None) -> BaseProcessor:
        """
        Get appropriate processor for the given file extension.
        
        Args:
            file_extension: File extension (e.g., '.pdf', '.docx')
            prefer_aws: Whether to prefer AWS processors. If None, uses settings.
            
        Returns:
            Instance of appropriate processor
            
        Raises:
            ProcessingError: If no processor is available for the file type
        """
        file_extension = file_extension.lower()
        
        # Determine whether to use AWS processors
        use_aws = prefer_aws if prefer_aws is not None else settings.USE_AWS_TEXTRACT
        
        # Try AWS processor first if enabled and available
        if use_aws and file_extension in self._aws_processors:
            try:
                processor_class = self._aws_processors[file_extension]
                return processor_class()
            except Exception as e:
                # Fallback to traditional processor if AWS fails
                print(f"AWS processor failed, falling back to traditional processor: {e}")
        
        # Use traditional processor
        if file_extension not in self._processors:
            raise ProcessingError(f"No processor available for file type: {file_extension}")
        
        processor_class = self._processors[file_extension]
        return processor_class()
    
    def get_aws_processor(self, file_extension: str) -> BaseProcessor:
        """
        Get AWS processor for the given file extension.
        
        Args:
            file_extension: File extension
            
        Returns:
            Instance of AWS processor
            
        Raises:
            ProcessingError: If no AWS processor is available for the file type
        """
        file_extension = file_extension.lower()
        
        if file_extension not in self._aws_processors:
            raise ProcessingError(f"No AWS processor available for file type: {file_extension}")
        
        processor_class = self._aws_processors[file_extension]
        return processor_class()
    
    def get_supported_extensions(self, include_aws: bool = True) -> list[str]:
        """
        Get list of supported file extensions.
        
        Args:
            include_aws: Whether to include AWS processor extensions.
        
        Returns:
            List of supported file extensions
        """
        extensions = list(self._processors.keys())
        if include_aws:
            extensions.extend(self._aws_processors.keys())
        
        # Remove duplicates and sort
        return sorted(list(set(extensions)))
    
    def is_supported(self, file_extension: str, include_aws: bool = True) -> bool:
        """
        Check if a file extension is supported.
        
        Args:
            file_extension: File extension to check
            include_aws: Whether to consider AWS processors.
            
        Returns:
            True if supported, False otherwise
        """
        file_extension = file_extension.lower()
        
        if file_extension in self._processors:
            return True
        
        if include_aws and file_extension in self._aws_processors:
            return True
        
        return False
    
    def get_processor_info(self) -> Dict[str, Dict[str, list]]:
        """
        Get information about available processors.
        
        Returns:
            Dictionary with processor information.
        """
        return {
            'traditional_processors': {
                'extensions': list(self._processors.keys()),
                'count': len(self._processors)
            },
            'aws_processors': {
                'extensions': list(self._aws_processors.keys()),
                'count': len(self._aws_processors)
            },
            'total_extensions': len(set(list(self._processors.keys()) + list(self._aws_processors.keys())))
        }


# Global factory instance
document_factory = DocumentProcessorFactory()

# Register processors
def register_default_processors():
    """Register default document processors."""
    from .pdf_processor import PDFProcessor
    from .docx_processor import DOCXProcessor
    from .txt_processor import TXTProcessor
    
    document_factory.register_processor('.pdf', PDFProcessor)
    document_factory.register_processor('.docx', DOCXProcessor)
    document_factory.register_processor('.txt', TXTProcessor)


def register_aws_processors():
    """Register AWS document processors."""
    try:
        from .aws_textract_processor import TextractProcessor
        
        # Register Textract processor for multiple file types
        # PDFs (can be processed with either traditional or AWS)
        document_factory.register_aws_processor('.pdf', TextractProcessor)
        
        # Image formats (only supported by AWS Textract)
        document_factory.register_aws_processor('.png', TextractProcessor)
        document_factory.register_aws_processor('.jpg', TextractProcessor)
        document_factory.register_aws_processor('.jpeg', TextractProcessor)
        document_factory.register_aws_processor('.tiff', TextractProcessor)
        document_factory.register_aws_processor('.bmp', TextractProcessor)
        
        print("AWS processors registered successfully")
        
    except ImportError as e:
        print(f"AWS processors not available: {e}")
    except Exception as e:
        print(f"Failed to register AWS processors: {e}")


def register_all_processors():
    """Register all available processors."""
    register_default_processors()
    register_aws_processors()


# Auto-register processors
register_all_processors()