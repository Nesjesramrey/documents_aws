"""
DOCX document processor using python-docx for text extraction and metadata.
"""
import os
from typing import Dict, Any
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from .base_processor import BaseProcessor, ProcessingError


class DOCXProcessor(BaseProcessor):
    """Processor for DOCX documents using python-docx."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.docx']
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from DOCX file.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Extracted text content
            
        Raises:
            ProcessingError: If text extraction fails
        """
        try:
            doc = Document(file_path)
            
            # Extract text from paragraphs
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():  # Only add non-empty paragraphs
                    text_content.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_content.append(' | '.join(row_text))
            
            return '\n\n'.join(text_content)
            
        except FileNotFoundError:
            raise ProcessingError(f"DOCX file not found: {file_path}")
        except PackageNotFoundError:
            raise ProcessingError(f"Invalid DOCX file format: {file_path}")
        except Exception as e:
            raise ProcessingError(f"Failed to extract text from DOCX: {str(e)}")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from DOCX file.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Dictionary containing DOCX metadata
            
        Raises:
            ProcessingError: If metadata extraction fails
        """
        try:
            metadata = {}
            
            # Get file size
            metadata['file_size'] = self.get_file_size(file_path)
            
            doc = Document(file_path)
            
            # Count paragraphs and tables
            metadata['paragraph_count'] = len([p for p in doc.paragraphs if p.text.strip()])
            metadata['table_count'] = len(doc.tables)
            
            # Extract core properties if available
            core_props = doc.core_properties
            if core_props:
                metadata['title'] = core_props.title
                metadata['author'] = core_props.author
                metadata['subject'] = core_props.subject
                metadata['keywords'] = core_props.keywords
                metadata['comments'] = core_props.comments
                metadata['category'] = core_props.category
                metadata['created'] = str(core_props.created) if core_props.created else None
                metadata['modified'] = str(core_props.modified) if core_props.modified else None
                metadata['last_modified_by'] = core_props.last_modified_by
                metadata['revision'] = core_props.revision
            
            # Document statistics
            metadata['page_count'] = self._estimate_page_count(doc)
            
            # Additional file information
            metadata['file_extension'] = os.path.splitext(file_path)[1].lower()
            metadata['processor_type'] = 'DOCXProcessor'
            
            return metadata
            
        except FileNotFoundError:
            raise ProcessingError(f"DOCX file not found: {file_path}")
        except PackageNotFoundError:
            raise ProcessingError(f"Invalid DOCX file format: {file_path}")
        except Exception as e:
            raise ProcessingError(f"Failed to extract metadata from DOCX: {str(e)}")
    
    def _estimate_page_count(self, doc: Document) -> int:
        """
        Estimate page count based on content.
        
        Args:
            doc: Document object
            
        Returns:
            Estimated page count
        """
        try:
            # Simple estimation: assume ~500 words per page
            total_words = 0
            for paragraph in doc.paragraphs:
                total_words += len(paragraph.text.split())
            
            # Add words from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        total_words += len(cell.text.split())
            
            # Estimate pages (minimum 1 page)
            estimated_pages = max(1, (total_words + 499) // 500)  # Round up
            return estimated_pages
            
        except Exception:
            return 1  # Default to 1 page if estimation fails
    
    def is_docx_readable(self, file_path: str) -> bool:
        """
        Check if DOCX file is readable (not corrupted).
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            True if DOCX is readable, False otherwise
        """
        try:
            doc = Document(file_path)
            # Try to access basic properties to verify readability
            _ = len(doc.paragraphs)
            return True
            
        except Exception:
            return False
    
    def get_document_structure(self, file_path: str) -> Dict[str, Any]:
        """
        Get document structure information.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Dictionary containing document structure info
            
        Raises:
            ProcessingError: If structure analysis fails
        """
        try:
            doc = Document(file_path)
            
            structure = {
                'total_paragraphs': len(doc.paragraphs),
                'non_empty_paragraphs': len([p for p in doc.paragraphs if p.text.strip()]),
                'total_tables': len(doc.tables),
                'sections': len(doc.sections),
                'styles_used': []
            }
            
            # Collect unique styles used
            styles_used = set()
            for paragraph in doc.paragraphs:
                if paragraph.style and paragraph.style.name:
                    styles_used.add(paragraph.style.name)
            
            structure['styles_used'] = list(styles_used)
            
            return structure
            
        except Exception as e:
            raise ProcessingError(f"Failed to analyze document structure: {str(e)}")