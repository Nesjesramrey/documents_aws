"""
Document display component for the document processing application.
"""

import streamlit as st
from typing import Dict, Any, Optional
import math
from datetime import datetime

from models.document_models import ProcessedDocument
from config.settings import settings


class DocumentDisplayComponent:
    """Component for displaying document content and metadata."""
    
    def __init__(self):
        """Initialize the document display component."""
        self.chars_per_page = 2000  # Approximate characters per page for pagination
        self.preview_chars = 1000   # Characters to show in preview mode
    
    def render_content(self, content: str, show_full: bool = False) -> None:
        """
        Render document content with optional pagination.
        
        Args:
            content: The document content to display
            show_full: Whether to show full content or paginated view
        """
        st.subheader("📄 Document Content")
        
        if not content:
            st.warning("⚠️ No content available to display.")
            return
        
        if show_full or len(content) <= self.chars_per_page:
            # Show full content or content is short enough
            self._render_full_content(content)
        else:
            # Show paginated content
            self._render_paginated_content(content)
    
    def render_metadata(self, metadata: Dict[str, Any]) -> None:
        """
        Render document metadata in an organized format.
        
        Args:
            metadata: Dictionary containing document metadata
        """
        st.subheader("📊 Document Metadata")
        
        if not metadata:
            st.info("ℹ️ No metadata available for this document.")
            return
        
        # Create columns for better layout
        col1, col2 = st.columns(2)
        
        # Basic metadata
        basic_info = self._extract_basic_metadata(metadata)
        with col1:
            st.markdown("**📋 Basic Information**")
            for key, value in basic_info.items():
                st.write(f"**{key}:** {value}")
        
        # Technical metadata
        technical_info = self._extract_technical_metadata(metadata)
        with col2:
            st.markdown("**⚙️ Technical Details**")
            for key, value in technical_info.items():
                st.write(f"**{key}:** {value}")
        
        # Additional metadata in expander
        additional_info = self._extract_additional_metadata(metadata)
        if additional_info:
            with st.expander("🔍 Additional Metadata"):
                for key, value in additional_info.items():
                    st.write(f"**{key}:** {value}")
    
    def render_preview(self, content: str, max_chars: int = 1000) -> None:
        """
        Render a preview of document content.
        
        Args:
            content: The document content to preview
            max_chars: Maximum characters to show in preview
        """
        st.subheader("👁️ Content Preview")
        
        if not content:
            st.warning("⚠️ No content available for preview.")
            return
        
        # Truncate content if too long
        preview_content = content[:max_chars]
        if len(content) > max_chars:
            preview_content += "\n\n... (content truncated)"
        
        # Display preview in a text area
        st.text_area(
            "Document Preview",
            value=preview_content,
            height=300,
            disabled=True,
            help=f"Showing first {min(len(content), max_chars)} characters"
        )
        
        # Show content statistics
        self._render_content_stats(content)
        
        # Option to view full content
        if len(content) > max_chars:
            if st.button("📖 View Full Content"):
                st.session_state['show_full_content'] = True
                st.rerun()
    
    def render_document_summary(self, document: ProcessedDocument) -> None:
        """
        Render a comprehensive summary of the document.
        
        Args:
            document: The processed document to summarize
        """
        st.subheader("📋 Document Summary")
        
        # Create metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📄 Pages", document.page_count or "N/A")
        
        with col2:
            st.metric("📝 Words", f"{document.word_count:,}")
        
        with col3:
            chars = len(document.content)
            st.metric("🔤 Characters", f"{chars:,}")
        
        with col4:
            file_type = document.file_type.upper()
            st.metric("📁 Type", file_type)
        
        # Processing information
        with st.expander("⚙️ Processing Information"):
            st.write(f"**Filename:** {document.filename}")
            st.write(f"**Upload Time:** {document.upload_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            st.write(f"**Processing Status:** {document.processing_status}")
            
            # Estimated reading time
            reading_time = self._calculate_reading_time(document.word_count)
            st.write(f"**Estimated Reading Time:** {reading_time}")
    
    def render_content_analysis(self, content: str) -> None:
        """
        Render basic content analysis.
        
        Args:
            content: The document content to analyze
        """
        if not content:
            return
        
        st.subheader("📈 Content Analysis")
        
        # Basic statistics
        stats = self._analyze_content(content)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📊 Text Statistics**")
            st.write(f"**Sentences:** {stats['sentences']:,}")
            st.write(f"**Paragraphs:** {stats['paragraphs']:,}")
            st.write(f"**Average Words per Sentence:** {stats['avg_words_per_sentence']:.1f}")
        
        with col2:
            st.markdown("**📝 Content Characteristics**")
            st.write(f"**Unique Words:** {stats['unique_words']:,}")
            st.write(f"**Longest Word:** {stats['longest_word']}")
            st.write(f"**Average Word Length:** {stats['avg_word_length']:.1f}")
    
    def _render_full_content(self, content: str) -> None:
        """Render the full document content."""
        st.text_area(
            "Full Document Content",
            value=content,
            height=600,
            disabled=True,
            help="Complete document content"
        )
        
        # Content statistics
        self._render_content_stats(content)
    
    def _render_paginated_content(self, content: str) -> None:
        """Render content with pagination controls."""
        total_pages = math.ceil(len(content) / self.chars_per_page)
        
        # Initialize page number in session state
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 1
        
        # Page navigation controls
        col1, col2, col3, col4, col5 = st.columns([1, 1, 2, 1, 1])
        
        with col1:
            if st.button("⏮️ First") and st.session_state.current_page > 1:
                st.session_state.current_page = 1
                st.rerun()
        
        with col2:
            if st.button("◀️ Previous") and st.session_state.current_page > 1:
                st.session_state.current_page -= 1
                st.rerun()
        
        with col3:
            st.write(f"Page {st.session_state.current_page} of {total_pages}")
        
        with col4:
            if st.button("Next ▶️") and st.session_state.current_page < total_pages:
                st.session_state.current_page += 1
                st.rerun()
        
        with col5:
            if st.button("Last ⏭️") and st.session_state.current_page < total_pages:
                st.session_state.current_page = total_pages
                st.rerun()
        
        # Calculate content slice for current page
        start_idx = (st.session_state.current_page - 1) * self.chars_per_page
        end_idx = start_idx + self.chars_per_page
        page_content = content[start_idx:end_idx]
        
        # Display current page content
        st.text_area(
            f"Page {st.session_state.current_page} Content",
            value=page_content,
            height=500,
            disabled=True,
            help=f"Showing characters {start_idx:,} to {min(end_idx, len(content)):,}"
        )
        
        # Progress bar
        progress = st.session_state.current_page / total_pages
        st.progress(progress, text=f"Reading Progress: {progress:.1%}")
    
    def _render_content_stats(self, content: str) -> None:
        """Render content statistics."""
        stats = self._analyze_content(content)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Words", f"{stats['words']:,}")
        
        with col2:
            st.metric("Characters", f"{len(content):,}")
        
        with col3:
            st.metric("Sentences", f"{stats['sentences']:,}")
        
        with col4:
            reading_time = self._calculate_reading_time(stats['words'])
            st.metric("Reading Time", reading_time)
    
    def _extract_basic_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract basic metadata for display."""
        basic_keys = [
            'filename', 'file_type', 'file_size', 'page_count', 
            'word_count', 'upload_timestamp', 'processing_status'
        ]
        
        basic_info = {}
        for key in basic_keys:
            if key in metadata:
                value = metadata[key]
                if key == 'file_size' and isinstance(value, (int, float)):
                    # Convert bytes to MB
                    basic_info['File Size'] = f"{value / (1024*1024):.2f} MB"
                elif key == 'upload_timestamp' and isinstance(value, datetime):
                    basic_info['Upload Time'] = value.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # Format key name
                    display_key = key.replace('_', ' ').title()
                    basic_info[display_key] = str(value)
        
        return basic_info
    
    def _extract_technical_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract technical metadata for display."""
        technical_keys = [
            'mime_type', 'encoding', 'language', 'creation_date',
            'modification_date', 'author', 'title', 'subject'
        ]
        
        technical_info = {}
        for key in technical_keys:
            if key in metadata and metadata[key]:
                display_key = key.replace('_', ' ').title()
                technical_info[display_key] = str(metadata[key])
        
        return technical_info
    
    def _extract_additional_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Extract additional metadata not covered in basic or technical."""
        excluded_keys = {
            'filename', 'file_type', 'file_size', 'page_count', 'word_count',
            'upload_timestamp', 'processing_status', 'mime_type', 'encoding',
            'language', 'creation_date', 'modification_date', 'author', 'title', 'subject'
        }
        
        additional_info = {}
        for key, value in metadata.items():
            if key not in excluded_keys and value is not None:
                display_key = key.replace('_', ' ').title()
                additional_info[display_key] = str(value)
        
        return additional_info
    
    def _analyze_content(self, content: str) -> Dict[str, Any]:
        """Analyze content and return statistics."""
        if not content:
            return {
                'words': 0, 'sentences': 0, 'paragraphs': 0,
                'unique_words': 0, 'longest_word': '', 'avg_word_length': 0,
                'avg_words_per_sentence': 0
            }
        
        # Basic counts
        words = content.split()
        sentences = content.count('.') + content.count('!') + content.count('?')
        paragraphs = len([p for p in content.split('\n\n') if p.strip()])
        
        # Word analysis
        unique_words = len(set(word.lower().strip('.,!?;:"()[]{}') for word in words))
        longest_word = max(words, key=len, default='') if words else ''
        avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
        avg_words_per_sentence = len(words) / sentences if sentences > 0 else 0
        
        return {
            'words': len(words),
            'sentences': max(sentences, 1),  # At least 1 sentence
            'paragraphs': max(paragraphs, 1),  # At least 1 paragraph
            'unique_words': unique_words,
            'longest_word': longest_word,
            'avg_word_length': avg_word_length,
            'avg_words_per_sentence': avg_words_per_sentence
        }
    
    def _calculate_reading_time(self, word_count: int) -> str:
        """Calculate estimated reading time based on word count."""
        # Average reading speed: 200-250 words per minute
        words_per_minute = 225
        minutes = word_count / words_per_minute
        
        if minutes < 1:
            return "< 1 minute"
        elif minutes < 60:
            return f"{int(minutes)} minute{'s' if minutes != 1 else ''}"
        else:
            hours = int(minutes // 60)
            remaining_minutes = int(minutes % 60)
            return f"{hours}h {remaining_minutes}m"
    
    def clear_pagination(self) -> None:
        """Clear pagination state."""
        if 'current_page' in st.session_state:
            del st.session_state['current_page']
        if 'show_full_content' in st.session_state:
            del st.session_state['show_full_content']