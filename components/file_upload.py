"""
File upload component for the document processing application.
"""

import streamlit as st
from typing import Optional, List, Dict, Any
from pathlib import Path
import os
from datetime import datetime

from config.settings import settings
from utils.error_handler import ErrorHandler


class FileUploadComponent:
    """Component for handling file uploads with validation and display."""
    
    def __init__(self):
        """Initialize the file upload component."""
        self.error_handler = ErrorHandler()
        self.max_file_size = settings.get_file_size_bytes()
        self.supported_formats = settings.SUPPORTED_FORMATS
    
    def render(self) -> Optional[st.runtime.uploaded_file_manager.UploadedFile]:
        """
        Render the file upload interface.
        
        Returns:
            Optional uploaded file if valid, None otherwise
        """
        st.subheader("📁 Upload Document")
        
        # Display supported formats and size limit
        self._display_upload_info()
        
        # File uploader widget
        uploaded_file = st.file_uploader(
            "Choose a document to process",
            type=[fmt.lstrip('.') for fmt in self.supported_formats],
            help=f"Supported formats: {', '.join(self.supported_formats)}. Max size: {settings.MAX_FILE_SIZE_MB}MB"
        )
        
        if uploaded_file is not None:
            # Validate the uploaded file
            if self.validate_file(uploaded_file):
                # Display file information
                self.display_file_info(uploaded_file)
                
                # Show success message
                st.success("✅ File uploaded successfully!")
                
                return uploaded_file
            else:
                # File validation failed, error message already displayed
                return None
        
        return None
    
    def validate_file(self, file: st.runtime.uploaded_file_manager.UploadedFile) -> bool:
        """
        Validate the uploaded file.
        
        Args:
            file: The uploaded file to validate
            
        Returns:
            True if file is valid, False otherwise
        """
        try:
            # Check file size
            if file.size > self.max_file_size:
                error_msg = f"File size ({file.size / (1024*1024):.1f}MB) exceeds maximum allowed size ({settings.MAX_FILE_SIZE_MB}MB)"
                st.error(f"❌ {error_msg}")
                return False
            
            # Check file format
            file_ext = Path(file.name).suffix.lower()
            if not settings.is_supported_format(file.name):
                error_msg = f"File format '{file_ext}' is not supported. Supported formats: {', '.join(self.supported_formats)}"
                st.error(f"❌ {error_msg}")
                return False
            
            # Check if file is empty
            if file.size == 0:
                st.error("❌ File is empty. Please upload a file with content.")
                return False
            
            # Additional validation for file content (basic check)
            if not self._validate_file_content(file):
                return False
            
            return True
            
        except Exception as e:
            error_msg = self.error_handler.handle_upload_error(e)
            st.error(f"❌ {error_msg}")
            return False
    
    def display_file_info(self, file: st.runtime.uploaded_file_manager.UploadedFile) -> None:
        """
        Display information about the uploaded file.
        
        Args:
            file: The uploaded file to display info for
        """
        # Create columns for file information
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("📄 Filename", file.name)
        
        with col2:
            file_size_mb = file.size / (1024 * 1024)
            st.metric("📏 File Size", f"{file_size_mb:.2f} MB")
        
        with col3:
            file_ext = Path(file.name).suffix.upper()
            st.metric("📋 Format", file_ext)
        
        # Additional file details in an expander
        with st.expander("📊 Detailed File Information"):
            file_info = self._get_detailed_file_info(file)
            
            for key, value in file_info.items():
                st.write(f"**{key}:** {value}")
    
    def _display_upload_info(self) -> None:
        """Display information about upload requirements."""
        st.info(
            f"**Upload Requirements:**\n"
            f"• Supported formats: {', '.join(self.supported_formats)}\n"
            f"• Maximum file size: {settings.MAX_FILE_SIZE_MB} MB\n"
            f"• Files must contain readable text content"
        )
    
    def _validate_file_content(self, file: st.runtime.uploaded_file_manager.UploadedFile) -> bool:
        """
        Perform basic content validation on the uploaded file.
        
        Args:
            file: The uploaded file to validate
            
        Returns:
            True if content is valid, False otherwise
        """
        try:
            # Reset file pointer to beginning
            file.seek(0)
            
            # Read a small portion to check if file is readable
            file_ext = Path(file.name).suffix.lower()
            
            if file_ext == '.txt':
                # For text files, try to read and decode
                try:
                    content = file.read(1024).decode('utf-8')
                    if not content.strip():
                        st.error("❌ Text file appears to be empty or contains no readable content.")
                        return False
                except UnicodeDecodeError:
                    st.error("❌ Text file contains invalid characters or encoding.")
                    return False
            
            elif file_ext in ['.pdf', '.docx']:
                # For PDF and DOCX, just check if file has content
                # Detailed validation will be done by processors
                file_header = file.read(10)
                if not file_header:
                    st.error("❌ File appears to be corrupted or empty.")
                    return False
            
            # Reset file pointer for later processing
            file.seek(0)
            return True
            
        except Exception as e:
            st.error(f"❌ Error validating file content: {str(e)}")
            return False
    
    def _get_detailed_file_info(self, file: st.runtime.uploaded_file_manager.UploadedFile) -> Dict[str, Any]:
        """
        Get detailed information about the uploaded file.
        
        Args:
            file: The uploaded file
            
        Returns:
            Dictionary containing detailed file information
        """
        file_ext = Path(file.name).suffix.lower()
        file_size_kb = file.size / 1024
        
        info = {
            "Full Filename": file.name,
            "File Extension": file_ext,
            "File Size (bytes)": f"{file.size:,}",
            "File Size (KB)": f"{file_size_kb:.2f}",
            "Upload Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "MIME Type": getattr(file, 'type', 'Unknown')
        }
        
        # Add format-specific information
        if file_ext == '.pdf':
            info["Document Type"] = "Portable Document Format"
            info["Expected Content"] = "Text, images, and formatting"
        elif file_ext == '.docx':
            info["Document Type"] = "Microsoft Word Document"
            info["Expected Content"] = "Text, images, and formatting"
        elif file_ext == '.txt':
            info["Document Type"] = "Plain Text Document"
            info["Expected Content"] = "Plain text only"
        
        return info
    
    def render_upload_tips(self) -> None:
        """Render helpful tips for file uploads."""
        with st.expander("💡 Upload Tips"):
            st.markdown("""
            **For best results:**
            
            📄 **PDF Files:**
            - Ensure text is selectable (not scanned images)
            - Avoid password-protected files
            - Keep file size under 10MB
            
            📝 **Word Documents (.docx):**
            - Use modern .docx format (not .doc)
            - Ensure document contains readable text
            - Complex formatting may be simplified
            
            📋 **Text Files (.txt):**
            - Use UTF-8 encoding when possible
            - Plain text works best
            - Avoid special characters if possible
            
            ⚠️ **Common Issues:**
            - Scanned PDFs may not extract text properly
            - Very large files may take longer to process
            - Corrupted files will be rejected
            """)
    
    def clear_upload(self) -> None:
        """Clear the current upload from session state."""
        if 'uploaded_file' in st.session_state:
            del st.session_state['uploaded_file']
        if 'processed_document' in st.session_state:
            del st.session_state['processed_document']
        st.rerun()