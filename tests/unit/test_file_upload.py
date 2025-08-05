"""
Unit tests for the file upload component.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import streamlit as st
from io import BytesIO
from pathlib import Path

from components.file_upload import FileUploadComponent
from config.settings import settings


class TestFileUploadComponent:
    """Test cases for FileUploadComponent."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.component = FileUploadComponent()
    
    def create_mock_uploaded_file(self, name: str, size: int, content: bytes = b"test content") -> Mock:
        """Create a mock uploaded file for testing."""
        mock_file = Mock()
        mock_file.name = name
        mock_file.size = size
        mock_file.type = "application/pdf" if name.endswith('.pdf') else "text/plain"
        mock_file.read.return_value = content
        mock_file.seek = Mock()
        return mock_file
    
    def test_init(self):
        """Test component initialization."""
        assert self.component.max_file_size == settings.get_file_size_bytes()
        assert self.component.supported_formats == settings.SUPPORTED_FORMATS
        assert self.component.error_handler is not None
    
    @patch('streamlit.subheader')
    @patch('streamlit.file_uploader')
    @patch('streamlit.info')
    def test_render_no_file(self, mock_info, mock_uploader, mock_subheader):
        """Test render method when no file is uploaded."""
        mock_uploader.return_value = None
        
        result = self.component.render()
        
        assert result is None
        mock_subheader.assert_called_once_with("📁 Upload Document")
        mock_info.assert_called_once()
        mock_uploader.assert_called_once()
    
    @patch('streamlit.subheader')
    @patch('streamlit.file_uploader')
    @patch('streamlit.info')
    @patch('streamlit.success')
    def test_render_valid_file(self, mock_success, mock_info, mock_uploader, mock_subheader):
        """Test render method with valid file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024)
        mock_uploader.return_value = mock_file
        
        with patch.object(self.component, 'validate_file', return_value=True), \
             patch.object(self.component, 'display_file_info'):
            
            result = self.component.render()
            
            assert result == mock_file
            mock_success.assert_called_once_with("✅ File uploaded successfully!")
    
    @patch('streamlit.subheader')
    @patch('streamlit.file_uploader')
    @patch('streamlit.info')
    def test_render_invalid_file(self, mock_info, mock_uploader, mock_subheader):
        """Test render method with invalid file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024)
        mock_uploader.return_value = mock_file
        
        with patch.object(self.component, 'validate_file', return_value=False):
            result = self.component.render()
            
            assert result is None
    
    def test_validate_file_valid_pdf(self):
        """Test file validation with valid PDF file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024 * 1024)  # 1MB
        
        with patch.object(self.component, '_validate_file_content', return_value=True):
            result = self.component.validate_file(mock_file)
            
            assert result is True
    
    def test_validate_file_valid_docx(self):
        """Test file validation with valid DOCX file."""
        mock_file = self.create_mock_uploaded_file("test.docx", 2 * 1024 * 1024)  # 2MB
        
        with patch.object(self.component, '_validate_file_content', return_value=True):
            result = self.component.validate_file(mock_file)
            
            assert result is True
    
    def test_validate_file_valid_txt(self):
        """Test file validation with valid TXT file."""
        mock_file = self.create_mock_uploaded_file("test.txt", 512 * 1024)  # 512KB
        
        with patch.object(self.component, '_validate_file_content', return_value=True):
            result = self.component.validate_file(mock_file)
            
            assert result is True
    
    @patch('streamlit.error')
    def test_validate_file_too_large(self, mock_error):
        """Test file validation with file too large."""
        large_size = settings.get_file_size_bytes() + 1
        mock_file = self.create_mock_uploaded_file("test.pdf", large_size)
        
        result = self.component.validate_file(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "exceeds maximum allowed size" in mock_error.call_args[0][0]
    
    @patch('streamlit.error')
    def test_validate_file_unsupported_format(self, mock_error):
        """Test file validation with unsupported format."""
        mock_file = self.create_mock_uploaded_file("test.xyz", 1024)
        
        result = self.component.validate_file(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "not supported" in mock_error.call_args[0][0]
    
    @patch('streamlit.error')
    def test_validate_file_empty(self, mock_error):
        """Test file validation with empty file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 0)
        
        result = self.component.validate_file(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "empty" in mock_error.call_args[0][0]
    
    @patch('streamlit.error')
    def test_validate_file_exception(self, mock_error):
        """Test file validation when exception occurs."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024)
        
        with patch.object(self.component, '_validate_file_content', side_effect=Exception("Test error")):
            result = self.component.validate_file(mock_file)
            
            assert result is False
            mock_error.assert_called_once()
    
    @patch('streamlit.columns')
    @patch('streamlit.metric')
    @patch('streamlit.expander')
    @patch('streamlit.write')
    def test_display_file_info(self, mock_write, mock_expander, mock_metric, mock_columns):
        """Test file information display."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024 * 1024)
        
        # Create mock columns that support context manager protocol
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col, mock_col]
        
        # Create mock expander that supports context manager protocol
        mock_expander_obj = Mock()
        mock_expander_obj.__enter__ = Mock(return_value=mock_expander_obj)
        mock_expander_obj.__exit__ = Mock(return_value=None)
        mock_expander.return_value = mock_expander_obj
        
        with patch.object(self.component, '_get_detailed_file_info', return_value={"key": "value"}):
            self.component.display_file_info(mock_file)
            
            mock_columns.assert_called_once_with(3)
            mock_expander.assert_called_once()
    
    def test_validate_file_content_txt_valid(self):
        """Test content validation for valid text file."""
        mock_file = self.create_mock_uploaded_file("test.txt", 1024, b"Hello world")
        
        result = self.component._validate_file_content(mock_file)
        
        assert result is True
        mock_file.seek.assert_called_with(0)
    
    @patch('streamlit.error')
    def test_validate_file_content_txt_empty(self, mock_error):
        """Test content validation for empty text file."""
        mock_file = self.create_mock_uploaded_file("test.txt", 1024, b"   ")
        
        result = self.component._validate_file_content(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "empty" in mock_error.call_args[0][0]
    
    @patch('streamlit.error')
    def test_validate_file_content_txt_invalid_encoding(self, mock_error):
        """Test content validation for text file with invalid encoding."""
        mock_file = self.create_mock_uploaded_file("test.txt", 1024, b'\xff\xfe\x00\x00')
        mock_file.read.side_effect = UnicodeDecodeError('utf-8', b'\xff\xfe\x00\x00', 0, 1, 'invalid start byte')
        
        result = self.component._validate_file_content(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "invalid characters" in mock_error.call_args[0][0]
    
    def test_validate_file_content_pdf_valid(self):
        """Test content validation for valid PDF file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024, b"%PDF-1.4")
        
        result = self.component._validate_file_content(mock_file)
        
        assert result is True
    
    @patch('streamlit.error')
    def test_validate_file_content_pdf_empty(self, mock_error):
        """Test content validation for empty PDF file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024, b"")
        
        result = self.component._validate_file_content(mock_file)
        
        assert result is False
        mock_error.assert_called_once()
        assert "corrupted or empty" in mock_error.call_args[0][0]
    
    def test_get_detailed_file_info_pdf(self):
        """Test detailed file info for PDF file."""
        mock_file = self.create_mock_uploaded_file("test.pdf", 1024)
        
        info = self.component._get_detailed_file_info(mock_file)
        
        assert info["Full Filename"] == "test.pdf"
        assert info["File Extension"] == ".pdf"
        assert info["Document Type"] == "Portable Document Format"
        assert "Upload Time" in info
    
    def test_get_detailed_file_info_docx(self):
        """Test detailed file info for DOCX file."""
        mock_file = self.create_mock_uploaded_file("test.docx", 2048)
        
        info = self.component._get_detailed_file_info(mock_file)
        
        assert info["Full Filename"] == "test.docx"
        assert info["File Extension"] == ".docx"
        assert info["Document Type"] == "Microsoft Word Document"
    
    def test_get_detailed_file_info_txt(self):
        """Test detailed file info for TXT file."""
        mock_file = self.create_mock_uploaded_file("test.txt", 512)
        
        info = self.component._get_detailed_file_info(mock_file)
        
        assert info["Full Filename"] == "test.txt"
        assert info["File Extension"] == ".txt"
        assert info["Document Type"] == "Plain Text Document"
    
    @patch('streamlit.expander')
    @patch('streamlit.markdown')
    def test_render_upload_tips(self, mock_markdown, mock_expander):
        """Test rendering of upload tips."""
        mock_expander_obj = Mock()
        mock_expander.return_value.__enter__ = Mock(return_value=mock_expander_obj)
        mock_expander.return_value.__exit__ = Mock(return_value=None)
        
        self.component.render_upload_tips()
        
        mock_expander.assert_called_once_with("💡 Upload Tips")
        mock_markdown.assert_called_once()
    
    @patch('streamlit.session_state', {})
    @patch('streamlit.rerun')
    def test_clear_upload(self, mock_rerun):
        """Test clearing upload from session state."""
        # Set up session state
        st.session_state['uploaded_file'] = Mock()
        st.session_state['processed_document'] = Mock()
        
        self.component.clear_upload()
        
        assert 'uploaded_file' not in st.session_state
        assert 'processed_document' not in st.session_state
        mock_rerun.assert_called_once()
    
    @patch('streamlit.session_state', {})
    @patch('streamlit.rerun')
    def test_clear_upload_empty_session(self, mock_rerun):
        """Test clearing upload when session state is empty."""
        self.component.clear_upload()
        
        mock_rerun.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])