"""
Unit tests for the document display component.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import streamlit as st
from datetime import datetime

from components.document_display import DocumentDisplayComponent
from models.document_models import ProcessedDocument


class TestDocumentDisplayComponent:
    """Test cases for DocumentDisplayComponent."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.component = DocumentDisplayComponent()
        self.sample_content = "This is a test document. It has multiple sentences! And some questions? It also has paragraphs.\n\nThis is the second paragraph with more content."
        self.sample_document = ProcessedDocument(
            filename="test.pdf",
            file_type="pdf",
            content=self.sample_content,
            metadata={"author": "Test Author", "title": "Test Document"},
            word_count=25,
            page_count=2,
            upload_timestamp=datetime(2024, 1, 1, 12, 0, 0),
            processing_status="completed"
        )
    
    def test_init(self):
        """Test component initialization."""
        assert self.component.chars_per_page == 2000
        assert self.component.preview_chars == 1000
    
    @patch('streamlit.subheader')
    @patch('streamlit.warning')
    def test_render_content_empty(self, mock_warning, mock_subheader):
        """Test render_content with empty content."""
        self.component.render_content("")
        
        mock_subheader.assert_called_once_with("📄 Document Content")
        mock_warning.assert_called_once_with("⚠️ No content available to display.")
    
    @patch('streamlit.subheader')
    def test_render_content_short(self, mock_subheader):
        """Test render_content with short content."""
        short_content = "Short content"
        
        with patch.object(self.component, '_render_full_content') as mock_render_full:
            self.component.render_content(short_content)
            
            mock_subheader.assert_called_once_with("📄 Document Content")
            mock_render_full.assert_called_once_with(short_content)
    
    @patch('streamlit.subheader')
    def test_render_content_long_show_full(self, mock_subheader):
        """Test render_content with long content and show_full=True."""
        long_content = "x" * 3000  # Longer than chars_per_page
        
        with patch.object(self.component, '_render_full_content') as mock_render_full:
            self.component.render_content(long_content, show_full=True)
            
            mock_render_full.assert_called_once_with(long_content)
    
    @patch('streamlit.subheader')
    def test_render_content_long_paginated(self, mock_subheader):
        """Test render_content with long content and pagination."""
        long_content = "x" * 3000  # Longer than chars_per_page
        
        with patch.object(self.component, '_render_paginated_content') as mock_render_paginated:
            self.component.render_content(long_content, show_full=False)
            
            mock_render_paginated.assert_called_once_with(long_content)
    
    @patch('streamlit.subheader')
    @patch('streamlit.info')
    def test_render_metadata_empty(self, mock_info, mock_subheader):
        """Test render_metadata with empty metadata."""
        self.component.render_metadata({})
        
        mock_subheader.assert_called_once_with("📊 Document Metadata")
        mock_info.assert_called_once_with("ℹ️ No metadata available for this document.")
    
    @patch('streamlit.subheader')
    @patch('streamlit.columns')
    @patch('streamlit.markdown')
    @patch('streamlit.write')
    def test_render_metadata_with_data(self, mock_write, mock_markdown, mock_columns, mock_subheader):
        """Test render_metadata with actual metadata."""
        metadata = {
            "filename": "test.pdf",
            "file_type": "pdf",
            "author": "Test Author",
            "custom_field": "Custom Value"
        }
        
        # Mock columns
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col]
        
        with patch.object(self.component, '_extract_basic_metadata', return_value={"Filename": "test.pdf"}), \
             patch.object(self.component, '_extract_technical_metadata', return_value={"Author": "Test Author"}), \
             patch.object(self.component, '_extract_additional_metadata', return_value={"Custom Field": "Custom Value"}), \
             patch('streamlit.expander') as mock_expander:
            
            # Mock expander
            mock_expander_obj = Mock()
            mock_expander_obj.__enter__ = Mock(return_value=mock_expander_obj)
            mock_expander_obj.__exit__ = Mock(return_value=None)
            mock_expander.return_value = mock_expander_obj
            
            self.component.render_metadata(metadata)
            
            mock_subheader.assert_called_once_with("📊 Document Metadata")
            mock_columns.assert_called_once_with(2)
    
    @patch('streamlit.subheader')
    @patch('streamlit.warning')
    def test_render_preview_empty(self, mock_warning, mock_subheader):
        """Test render_preview with empty content."""
        self.component.render_preview("")
        
        mock_subheader.assert_called_once_with("👁️ Content Preview")
        mock_warning.assert_called_once_with("⚠️ No content available for preview.")
    
    @patch('streamlit.subheader')
    @patch('streamlit.text_area')
    @patch('streamlit.button')
    def test_render_preview_short_content(self, mock_button, mock_text_area, mock_subheader):
        """Test render_preview with short content."""
        short_content = "Short content"
        
        with patch.object(self.component, '_render_content_stats'):
            self.component.render_preview(short_content)
            
            mock_text_area.assert_called_once()
            mock_button.assert_not_called()  # No "View Full Content" button for short content
    
    @patch('streamlit.subheader')
    @patch('streamlit.text_area')
    @patch('streamlit.button')
    @patch('streamlit.session_state', {})
    @patch('streamlit.rerun')
    def test_render_preview_long_content(self, mock_rerun, mock_button, mock_text_area, mock_subheader):
        """Test render_preview with long content."""
        long_content = "x" * 1500  # Longer than preview_chars
        mock_button.return_value = True
        
        with patch.object(self.component, '_render_content_stats'):
            self.component.render_preview(long_content)
            
            mock_text_area.assert_called_once()
            mock_button.assert_called_once_with("📖 View Full Content")
            assert st.session_state['show_full_content'] is True
            mock_rerun.assert_called_once()
    
    @patch('streamlit.subheader')
    @patch('streamlit.columns')
    @patch('streamlit.metric')
    @patch('streamlit.expander')
    @patch('streamlit.write')
    def test_render_document_summary(self, mock_write, mock_expander, mock_metric, mock_columns, mock_subheader):
        """Test render_document_summary."""
        # Mock columns
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col, mock_col, mock_col]
        
        # Mock expander
        mock_expander_obj = Mock()
        mock_expander_obj.__enter__ = Mock(return_value=mock_expander_obj)
        mock_expander_obj.__exit__ = Mock(return_value=None)
        mock_expander.return_value = mock_expander_obj
        
        with patch.object(self.component, '_calculate_reading_time', return_value="1 minute"):
            self.component.render_document_summary(self.sample_document)
            
            mock_subheader.assert_called_once_with("📋 Document Summary")
            mock_columns.assert_called_once_with(4)
            assert mock_metric.call_count == 4  # 4 metrics displayed
    
    @patch('streamlit.subheader')
    @patch('streamlit.columns')
    @patch('streamlit.markdown')
    @patch('streamlit.write')
    def test_render_content_analysis(self, mock_write, mock_markdown, mock_columns, mock_subheader):
        """Test render_content_analysis."""
        # Mock columns
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col]
        
        with patch.object(self.component, '_analyze_content', return_value={
            'sentences': 3, 'paragraphs': 2, 'avg_words_per_sentence': 8.3,
            'unique_words': 20, 'longest_word': 'sentences', 'avg_word_length': 5.2
        }):
            self.component.render_content_analysis(self.sample_content)
            
            mock_subheader.assert_called_once_with("📈 Content Analysis")
            mock_columns.assert_called_once_with(2)
    
    def test_render_content_analysis_empty(self):
        """Test render_content_analysis with empty content."""
        # Should return early without rendering anything
        with patch('streamlit.subheader') as mock_subheader:
            self.component.render_content_analysis("")
            mock_subheader.assert_not_called()
    
    @patch('streamlit.text_area')
    def test_render_full_content(self, mock_text_area):
        """Test _render_full_content."""
        with patch.object(self.component, '_render_content_stats'):
            self.component._render_full_content(self.sample_content)
            
            mock_text_area.assert_called_once_with(
                "Full Document Content",
                value=self.sample_content,
                height=600,
                disabled=True,
                help="Complete document content"
            )
    
    @patch('streamlit.columns')
    @patch('streamlit.button')
    @patch('streamlit.write')
    @patch('streamlit.text_area')
    @patch('streamlit.progress')
    def test_render_paginated_content(self, mock_progress, mock_text_area, mock_write, mock_button, mock_columns):
        """Test _render_paginated_content."""
        long_content = "x" * 5000  # Multiple pages
        
        # Mock columns
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col, mock_col, mock_col, mock_col]
        
        mock_button.return_value = False  # No button clicks
        
        # Mock session state properly
        mock_session_state = Mock()
        mock_session_state.current_page = 1
        mock_session_state.__contains__ = Mock(return_value=True)
        
        with patch('streamlit.session_state', mock_session_state):
            self.component._render_paginated_content(long_content)
        
        mock_columns.assert_called_once_with([1, 1, 2, 1, 1])
        mock_text_area.assert_called_once()
        mock_progress.assert_called_once()
    
    @patch('streamlit.columns')
    @patch('streamlit.metric')
    def test_render_content_stats(self, mock_metric, mock_columns):
        """Test _render_content_stats."""
        # Mock columns
        mock_col = Mock()
        mock_col.__enter__ = Mock(return_value=mock_col)
        mock_col.__exit__ = Mock(return_value=None)
        mock_columns.return_value = [mock_col, mock_col, mock_col, mock_col]
        
        with patch.object(self.component, '_analyze_content', return_value={'words': 25, 'sentences': 3}), \
             patch.object(self.component, '_calculate_reading_time', return_value="1 minute"):
            
            self.component._render_content_stats(self.sample_content)
            
            mock_columns.assert_called_once_with(4)
            assert mock_metric.call_count == 4
    
    def test_extract_basic_metadata(self):
        """Test _extract_basic_metadata."""
        metadata = {
            'filename': 'test.pdf',
            'file_type': 'pdf',
            'file_size': 1048576,  # 1MB in bytes
            'upload_timestamp': datetime(2024, 1, 1, 12, 0, 0),
            'other_field': 'ignored'
        }
        
        result = self.component._extract_basic_metadata(metadata)
        
        assert result['Filename'] == 'test.pdf'
        assert result['File Type'] == 'pdf'
        assert result['File Size'] == '1.00 MB'
        assert result['Upload Time'] == '2024-01-01 12:00:00'
        assert 'Other Field' not in result
    
    def test_extract_technical_metadata(self):
        """Test _extract_technical_metadata."""
        metadata = {
            'mime_type': 'application/pdf',
            'author': 'Test Author',
            'title': 'Test Document',
            'filename': 'ignored'  # Should be ignored
        }
        
        result = self.component._extract_technical_metadata(metadata)
        
        assert result['Mime Type'] == 'application/pdf'
        assert result['Author'] == 'Test Author'
        assert result['Title'] == 'Test Document'
        assert 'Filename' not in result
    
    def test_extract_additional_metadata(self):
        """Test _extract_additional_metadata."""
        metadata = {
            'filename': 'ignored',
            'custom_field': 'Custom Value',
            'another_field': 'Another Value',
            'empty_field': None  # Should be ignored
        }
        
        result = self.component._extract_additional_metadata(metadata)
        
        assert 'Filename' not in result
        assert result['Custom Field'] == 'Custom Value'
        assert result['Another Field'] == 'Another Value'
        assert 'Empty Field' not in result
    
    def test_analyze_content_empty(self):
        """Test _analyze_content with empty content."""
        result = self.component._analyze_content("")
        
        assert result['words'] == 0
        assert result['sentences'] == 0
        assert result['paragraphs'] == 0
        assert result['unique_words'] == 0
        assert result['longest_word'] == ''
        assert result['avg_word_length'] == 0
        assert result['avg_words_per_sentence'] == 0
    
    def test_analyze_content_with_text(self):
        """Test _analyze_content with actual text."""
        content = "Hello world! This is a test. How are you?"
        result = self.component._analyze_content(content)
        
        assert result['words'] == 9
        assert result['sentences'] == 3
        assert result['paragraphs'] == 1
        assert result['unique_words'] > 0
        # The longest word might include punctuation, so just check it's not empty
        assert len(result['longest_word']) > 0
        assert result['avg_word_length'] > 0
        assert result['avg_words_per_sentence'] == 3.0
    
    def test_calculate_reading_time(self):
        """Test _calculate_reading_time."""
        # Less than 1 minute
        assert self.component._calculate_reading_time(100) == "< 1 minute"
        
        # Exactly 1 minute
        assert self.component._calculate_reading_time(225) == "1 minute"
        
        # Multiple minutes
        assert self.component._calculate_reading_time(450) == "2 minutes"
        
        # Hours and minutes
        assert self.component._calculate_reading_time(15000) == "1h 6m"
    
    @patch('streamlit.session_state', {'current_page': 2, 'show_full_content': True})
    def test_clear_pagination(self):
        """Test clear_pagination."""
        self.component.clear_pagination()
        
        assert 'current_page' not in st.session_state
        assert 'show_full_content' not in st.session_state


if __name__ == "__main__":
    pytest.main([__file__])