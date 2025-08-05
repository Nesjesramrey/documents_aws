"""
PDF document processor using PyPDF2 for text extraction and metadata.
"""
import os
from typing import Dict, Any
from pypdf import PdfReader
from .base_processor import BaseProcessor, ProcessingError


class PDFProcessor(BaseProcessor):
    """Processor for PDF documents using PyPDF2."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.pdf']
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text content
            
        Raises:
            ProcessingError: If text extraction fails
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                
                # Extract text from all pages
                text_content = []
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():  # Only add non-empty pages
                            text_content.append(page_text)
                    except Exception as e:
                        # Log page extraction error but continue with other pages
                        print(f"Warning: Could not extract text from page {page_num + 1}: {e}")
                        continue
                
                return '\n\n'.join(text_content)
                
        except FileNotFoundError:
            raise ProcessingError(f"PDF file not found: {file_path}")
        except Exception as e:
            raise ProcessingError(f"Failed to extract text from PDF: {str(e)}")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Dictionary containing PDF metadata
            
        Raises:
            ProcessingError: If metadata extraction fails
        """
        try:
            metadata = {}
            
            # Get file size
            metadata['file_size'] = self.get_file_size(file_path)
            
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                
                # Get page count
                metadata['page_count'] = len(pdf_reader.pages)
                
                # Extract PDF metadata if available
                pdf_metadata = pdf_reader.metadata
                if pdf_metadata:
                    # Common PDF metadata fields
                    metadata['title'] = getattr(pdf_metadata, 'title', None)
                    metadata['author'] = getattr(pdf_metadata, 'author', None)
                    metadata['subject'] = getattr(pdf_metadata, 'subject', None)
                    metadata['creator'] = getattr(pdf_metadata, 'creator', None)
                    metadata['producer'] = getattr(pdf_metadata, 'producer', None)
                    metadata['creation_date'] = getattr(pdf_metadata, 'creation_date', None)
                    metadata['modification_date'] = getattr(pdf_metadata, 'modification_date', None)
                    
                    # Convert datetime objects to strings for JSON serialization
                    if metadata['creation_date']:
                        metadata['creation_date'] = str(metadata['creation_date'])
                    if metadata['modification_date']:
                        metadata['modification_date'] = str(metadata['modification_date'])
                
                # Check if PDF is encrypted
                metadata['is_encrypted'] = pdf_reader.is_encrypted
                
                # Additional file information
                metadata['file_extension'] = os.path.splitext(file_path)[1].lower()
                metadata['processor_type'] = 'PDFProcessor'
                
            return metadata
            
        except FileNotFoundError:
            raise ProcessingError(f"PDF file not found: {file_path}")
        except Exception as e:
            raise ProcessingError(f"Failed to extract metadata from PDF: {str(e)}")
    
    def is_pdf_readable(self, file_path: str) -> bool:
        """
        Check if PDF file is readable (not corrupted or encrypted).
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            True if PDF is readable, False otherwise
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                
                # Check if encrypted
                if pdf_reader.is_encrypted:
                    return False
                
                # Try to read first page to verify readability
                if len(pdf_reader.pages) > 0:
                    pdf_reader.pages[0].extract_text()
                
                return True
                
        except Exception:
            return False