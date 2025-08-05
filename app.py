"""
Main Streamlit application for document processing with AI capabilities.
"""

import streamlit as st
import logging
from typing import Optional, Dict, Any
from datetime import datetime
import traceback

# Import components
from components.file_upload import FileUploadComponent
from components.document_display import DocumentDisplayComponent
from components.ai_features import AIFeaturesComponent

# Import services
from services.document_service import DocumentService
from services.ai_service import AWSAIService

# Import models and utilities
from models.document_models import ProcessedDocument
from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import setup_logging, get_logger
from utils.performance_monitor import performance_monitor
from utils.session_optimizer import session_optimizer

# Configure logging
setup_logging()
logger = get_logger(__name__)


class DocumentProcessingApp:
    """Main application class for document processing."""
    
    def __init__(self):
        """Initialize the application."""
        self.document_service = DocumentService()
        self.ai_service = AWSAIService()
        self.error_handler = ErrorHandler()
        
        # Initialize components
        self.file_upload_component = FileUploadComponent()
        self.document_display_component = DocumentDisplayComponent()
        self.ai_features_component = AIFeaturesComponent()
        
        logger.info("DocumentProcessingApp initialized")
    
    def run(self):
        """Run the main application with comprehensive error handling."""
        try:
            # Configure Streamlit page
            self._configure_page()
            
            # Initialize session state
            self._initialize_session_state()
            
            # Validate session state integrity
            self._validate_session_state()
            
            # Render sidebar with error handling
            try:
                self._render_sidebar()
            except Exception as e:
                self._handle_component_error('sidebar', e)
                # Continue with minimal sidebar
                with st.sidebar:
                    st.error("⚠️ Sidebar error - using minimal mode")
                    if st.button("🔄 Refresh Page"):
                        st.rerun()
            
            # Render main content with error handling
            try:
                self._render_main_content()
            except Exception as e:
                self._handle_component_error('main_content', e)
                # Show minimal recovery interface
                st.error("❌ Main application error occurred")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("🔄 Refresh Page"):
                        st.rerun()
                with col2:
                    if st.button("🗑️ Clear Data"):
                        self._clear_all_data()
                        st.rerun()
                with col3:
                    if st.button("🏠 Reset App"):
                        # Clear all session state
                        for key in list(st.session_state.keys()):
                            del st.session_state[key]
                        st.rerun()
            
        except Exception as e:
            logger.critical(f"Critical application error: {str(e)}")
            
            # Show critical error interface
            st.error("🚨 Critical Application Error")
            st.markdown("The application encountered a critical error and cannot continue normally.")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Error Details:**")
                st.code(str(e))
            
            with col2:
                st.markdown("**Recovery Options:**")
                if st.button("🔄 Restart Application", type="primary"):
                    # Clear all session state and restart
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.rerun()
                
                if st.button("📋 Copy Error Info"):
                    error_info = f"Error: {str(e)}\nTimestamp: {datetime.now().isoformat()}\nSession: {st.session_state.get('session_id', 'unknown')}"
                    st.code(error_info)
            
            # Show full traceback in debug mode or if requested
            if st.session_state.get('debug_mode', False) or st.checkbox("Show full error trace"):
                st.code(traceback.format_exc())
    
    def _configure_page(self):
        """Configure Streamlit page settings."""
        st.set_page_config(
            page_title=settings.PAGE_TITLE,
            page_icon=settings.PAGE_ICON,
            layout=settings.LAYOUT,
            initial_sidebar_state="expanded",
            menu_items={
                'Get Help': None,
                'Report a bug': None,
                'About': f"""
                # {settings.PAGE_TITLE}
                
                A document processing application powered by AI that provides:
                - Document upload and text extraction
                - AI-powered summarization
                - Question answering capabilities
                - Structured data extraction
                
                Built with Streamlit and LangChain.
                """
            }
        )
    
    def _initialize_session_state(self):
        """Initialize session state variables."""
        # Document-related state
        if 'uploaded_file' not in st.session_state:
            st.session_state.uploaded_file = None
        
        if 'processed_document' not in st.session_state:
            st.session_state.processed_document = None
        
        if 'processing_status' not in st.session_state:
            st.session_state.processing_status = 'idle'  # idle, processing, completed, error
        
        # AI results state
        if 'summary_result' not in st.session_state:
            st.session_state.summary_result = None
        
        if 'qa_history' not in st.session_state:
            st.session_state.qa_history = []
        
        if 'extraction_result' not in st.session_state:
            st.session_state.extraction_result = None
        
        # UI state
        if 'show_full_content' not in st.session_state:
            st.session_state.show_full_content = False
        
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 1
        
        # Configuration state
        if 'debug_mode' not in st.session_state:
            st.session_state.debug_mode = False
        
        # Session management
        if 'session_id' not in st.session_state:
            st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.debug("Session state initialized")
    
    def _render_sidebar(self):
        """Render the application sidebar."""
        with st.sidebar:
            st.title("🔧 Configuration")
            
            # Application status
            self._render_app_status()
            
            st.divider()
            
            # Document management
            self._render_document_management()
            
            st.divider()
            
            # AI configuration
            self._render_ai_configuration()
            
            st.divider()
            
            # Debug and utilities
            self._render_debug_section()
    
    def _render_app_status(self):
        """Render application status in sidebar."""
        st.subheader("📊 Status")
        
        # Processing status
        status_color = {
            'idle': '⚪',
            'processing': '🟡',
            'completed': '🟢',
            'error': '🔴'
        }
        
        current_status = st.session_state.processing_status
        st.write(f"**Processing:** {status_color.get(current_status, '⚪')} {current_status.title()}")
        
        # Document status
        if st.session_state.processed_document:
            doc = st.session_state.processed_document
            st.write(f"**Document:** ✅ {doc.filename}")
            st.write(f"**Words:** {doc.word_count:,}")
            if doc.page_count:
                st.write(f"**Pages:** {doc.page_count}")
        else:
            st.write("**Document:** ❌ None loaded")
        
        # AI results status
        results_count = sum([
            1 if st.session_state.summary_result else 0,
            len(st.session_state.qa_history),
            1 if st.session_state.extraction_result else 0
        ])
        st.write(f"**AI Results:** {results_count} available")
    
    def _render_document_management(self):
        """Render document management controls."""
        st.subheader("📄 Document")
        
        # Clear document button
        if st.session_state.processed_document:
            if st.button("🗑️ Clear Document", help="Remove current document and all results"):
                self._clear_all_data()
                st.rerun()
        
        # Document info
        if st.session_state.processed_document:
            doc = st.session_state.processed_document
            with st.expander("📋 Document Info"):
                st.write(f"**Filename:** {doc.filename}")
                st.write(f"**Type:** {doc.file_type.upper()}")
                st.write(f"**Size:** {len(doc.content):,} characters")
                st.write(f"**Uploaded:** {doc.upload_timestamp.strftime('%Y-%m-%d %H:%M')}")
                st.write(f"**Status:** {doc.processing_status}")
    
    def _render_ai_configuration(self):
        """Render AI service status and controls."""
        st.subheader("🤖 AI Service Status")
        
        # AWS AI service status
        try:
            ai_status = self.ai_service.get_service_status()
            if ai_status.get('available', False):
                st.success("🟢 AWS AI Services Available")
                
                # Show enabled services
                services = ai_status.get('services', {})
                enabled_services = [service for service, status in services.items() if status]
                if enabled_services:
                    st.info(f"**Active Services:** {', '.join(enabled_services).title()}")
            else:
                st.error("🔴 AWS AI Services Unavailable")
                
                # Show configuration help
                with st.expander("❓ Configuration Help"):
                    st.write("**AWS AI Services are not available. Please check:**")
                    st.write("• AWS credentials are properly configured")
                    st.write("• AWS region is set correctly")
                    st.write("• Required AWS services are enabled in your account")
                    
        except Exception as e:
            st.error(f"🔴 AI Service Error: {str(e)}")
        
        # Clear AI results
        if any([st.session_state.summary_result, st.session_state.qa_history, st.session_state.extraction_result]):
            if st.button("🧹 Clear AI Results", help="Clear all AI processing results"):
                self._clear_ai_results()
                st.rerun()
    
    def _render_debug_section(self):
        """Render debug and utility controls."""
        st.subheader("🔍 Debug & Utils")
        
        # Debug mode toggle
        debug_mode = st.checkbox(
            "Debug Mode",
            value=st.session_state.debug_mode,
            help="Show additional debug information"
        )
        
        if debug_mode != st.session_state.debug_mode:
            st.session_state.debug_mode = debug_mode
            st.rerun()
        
        # Session info
        if st.session_state.debug_mode:
            with st.expander("🔧 Session Info"):
                st.write(f"**Session ID:** {st.session_state.session_id}")
                st.write(f"**Current Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Session state summary
                state_summary = {
                    'uploaded_file': bool(st.session_state.uploaded_file),
                    'processed_document': bool(st.session_state.processed_document),
                    'summary_result': bool(st.session_state.summary_result),
                    'qa_history_count': len(st.session_state.qa_history),
                    'extraction_result': bool(st.session_state.extraction_result)
                }
                
                st.json(state_summary)
        
        # Export session data
        if st.session_state.processed_document:
            if st.button("💾 Export Session", help="Export current session data"):
                self._export_session_data()
        
        # Performance monitoring
        if st.button("📊 Show Performance Stats", help="Show performance monitoring data"):
            self._show_performance_stats()
    
    def _render_main_content(self):
        """Render the main application content."""
        # Application header
        st.title(f"{settings.PAGE_ICON} {settings.PAGE_TITLE}")
        st.markdown("Upload documents and leverage AI for summarization, Q&A, and data extraction.")
        
        # Main content tabs  
        tab1, tab2, tab3 = st.tabs(["📁 Upload & Process", "📄 Document View", "🤖 AWS AI Features"])
        
        with tab1:
            self._render_upload_tab()
        
        with tab2:
            self._render_document_tab()
        
        with tab3:
            self._render_ai_tab()
        
        # Show debug info if enabled
        if st.session_state.debug_mode:
            self._render_debug_info()
    
    def _render_upload_tab(self):
        """Render the upload and processing tab with enhanced integration."""
        st.header("📁 Document Upload & Processing")
        
        # Show current status if document is already processed
        if st.session_state.processed_document:
            doc = st.session_state.processed_document
            
            st.success(f"✅ Document '{doc.filename}' is ready for AI processing!")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("📝 Words", f"{doc.word_count:,}")
            with col2:
                st.metric("📄 Pages", doc.page_count or "N/A")
            with col3:
                st.metric("📁 Type", doc.file_type.upper())
            with col4:
                processing_time = (datetime.now() - doc.upload_timestamp).total_seconds()
                st.metric("⏱️ Processed", f"{processing_time:.1f}s ago")
            
            # Quick actions
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("📄 View Document", help="Switch to document view"):
                    st.session_state.active_tab = "document"
                    st.rerun()
            
            with col2:
                if st.button("🤖 Start AI Analysis", help="Switch to AI features"):
                    st.session_state.active_tab = "ai"
                    st.rerun()
            
            with col3:
                if st.button("🔄 Upload New Document", help="Clear current and upload new"):
                    self._clear_all_data()
                    st.rerun()
            
            st.divider()
        
        # File upload component
        uploaded_file = self.file_upload_component.render()
        
        if uploaded_file is not None:
            # Store uploaded file in session state
            st.session_state.uploaded_file = uploaded_file
            
            # Show file comparison if we already have a processed document
            if st.session_state.processed_document:
                current_doc = st.session_state.processed_document
                
                if uploaded_file.name != current_doc.filename:
                    st.warning(f"⚠️ You're uploading a different file. Current: '{current_doc.filename}', New: '{uploaded_file.name}'")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("🔄 Replace Current Document", type="primary"):
                            self._clear_all_data()
                            self._process_uploaded_document(uploaded_file)
                    
                    with col2:
                        if st.button("❌ Cancel Upload"):
                            st.session_state.uploaded_file = None
                            st.rerun()
                else:
                    st.info("ℹ️ This file is already processed. Upload a different file or use the current document.")
            else:
                # Process document button for new uploads
                col1, col2 = st.columns([1, 3])
                
                with col1:
                    process_button = st.button("🚀 Process Document", type="primary")
                
                with col2:
                    if st.session_state.processing_status == 'processing':
                        st.info("🔄 Processing in progress...")
                    elif st.session_state.processing_status == 'completed':
                        st.success("✅ Document processed successfully!")
                    elif st.session_state.processing_status == 'error':
                        st.error("❌ Processing failed. Please try again.")
                
                if process_button:
                    self._process_uploaded_document(uploaded_file)
        
        # Processing status indicator
        if st.session_state.processing_status != 'idle':
            st.divider()
            
            status_colors = {
                'processing': '🟡',
                'completed': '🟢',
                'error': '🔴'
            }
            
            status_messages = {
                'processing': 'Document is being processed...',
                'completed': 'Document processing completed successfully!',
                'error': 'Document processing failed. Please check the file and try again.'
            }
            
            current_status = st.session_state.processing_status
            st.write(f"{status_colors.get(current_status, '⚪')} **Status:** {status_messages.get(current_status, 'Unknown status')}")
        
        # Show upload tips
        st.divider()
        self.file_upload_component.render_upload_tips()
        
        # Processing statistics (if available)
        if st.session_state.processed_document:
            st.divider()
            
            with st.expander("📊 Processing Statistics"):
                doc = st.session_state.processed_document
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Document Analysis:**")
                    st.write(f"• Total characters: {len(doc.content):,}")
                    st.write(f"• Word count: {doc.word_count:,}")
                    st.write(f"• Estimated reading time: {self._calculate_reading_time(doc.word_count)}")
                    
                    if doc.page_count:
                        st.write(f"• Pages: {doc.page_count}")
                        avg_words_per_page = doc.word_count / doc.page_count
                        st.write(f"• Average words per page: {avg_words_per_page:.0f}")
                
                with col2:
                    st.write("**Processing Info:**")
                    st.write(f"• File type: {doc.file_type.upper()}")
                    st.write(f"• Upload time: {doc.upload_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                    st.write(f"• Processing status: {doc.processing_status}")
                    
                    # AI readiness assessment
                    if doc.word_count < 50:
                        ai_readiness = "⚠️ Limited (very short document)"
                    elif doc.word_count < 500:
                        ai_readiness = "✅ Good (short document)"
                    elif doc.word_count < 5000:
                        ai_readiness = "✅ Excellent (medium document)"
                    else:
                        ai_readiness = "✅ Good (large document - may take longer)"
                    
                    st.write(f"• AI readiness: {ai_readiness}")
    
    def _calculate_reading_time(self, word_count: int) -> str:
        """Calculate estimated reading time."""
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
    
    def _render_document_tab(self):
        """Render the document viewing tab with enhanced integration."""
        st.header("📄 Document Content & Metadata")
        
        if not st.session_state.processed_document:
            st.info("👆 Please upload and process a document first.")
            
            # Show document capabilities preview
            with st.expander("📋 What you can do with processed documents"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("""
                    **📄 Content Viewing:**
                    - Preview document content
                    - View full text with pagination
                    - Search within document
                    - Export content
                    """)
                
                with col2:
                    st.markdown("""
                    **📊 Analysis:**
                    - Document metadata
                    - Content statistics
                    - Reading time estimation
                    - Text analysis
                    """)
            
            return
        
        doc = st.session_state.processed_document
        
        # Document summary with enhanced info
        try:
            self.document_display_component.render_document_summary(doc)
        except Exception as e:
            self._handle_component_error('document_display', e)
            
            # Fallback summary
            st.subheader("📋 Document Summary (Basic)")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("📝 Words", f"{doc.word_count:,}")
            with col2:
                st.metric("📄 Pages", doc.page_count or "N/A")
            with col3:
                st.metric("📁 Type", doc.file_type.upper())
        
        st.divider()
        
        # Enhanced content display options
        st.subheader("📖 Content Display Options")
        
        # Create tabs for different views
        view_tab1, view_tab2, view_tab3, view_tab4 = st.tabs(["👁️ Preview", "📖 Full Content", "📊 Metadata", "📈 Analysis"])
        
        with view_tab1:
            st.markdown("### 👁️ Content Preview")
            try:
                self.document_display_component.render_preview(doc.content)
                
                # Quick actions
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🤖 Summarize This", key="preview_summarize"):
                        st.info("💡 Switch to AI Features tab to generate a summary!")
                
                with col2:
                    if st.button("❓ Ask Questions", key="preview_qa"):
                        st.info("💡 Switch to AI Features tab to ask questions!")
                        
            except Exception as e:
                self._handle_component_error('document_display', e)
                st.text_area("Content Preview (Fallback)", value=doc.content[:1000] + "...", height=300, disabled=True)
        
        with view_tab2:
            st.markdown("### 📖 Full Document Content")
            try:
                self.document_display_component.render_content(doc.content, show_full=True)
                
                # Export options
                st.divider()
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.download_button(
                        "💾 Download Text",
                        data=doc.content,
                        file_name=f"{doc.filename}_content.txt",
                        mime="text/plain"
                    )
                
                with col2:
                    # Create formatted version
                    formatted_content = f"""Document: {doc.filename}
Type: {doc.file_type.upper()}
Words: {doc.word_count:,}
Processed: {doc.upload_timestamp.strftime('%Y-%m-%d %H:%M:%S')}

Content:
{'-' * 50}
{doc.content}
"""
                    st.download_button(
                        "📄 Download Formatted",
                        data=formatted_content,
                        file_name=f"{doc.filename}_formatted.txt",
                        mime="text/plain"
                    )
                
                with col3:
                    if st.button("📋 Copy to Clipboard"):
                        st.info("💡 Use Ctrl+A, Ctrl+C to copy the content above")
                        
            except Exception as e:
                self._handle_component_error('document_display', e)
                st.text_area("Full Content (Fallback)", value=doc.content, height=600, disabled=True)
        
        with view_tab3:
            st.markdown("### 📊 Document Metadata")
            try:
                self.document_display_component.render_metadata(doc.metadata)
                
                # Additional metadata
                st.divider()
                st.markdown("#### 🔍 Processing Information")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Processing Status:** {doc.processing_status}")
                    st.write(f"**Upload Time:** {doc.upload_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                    st.write(f"**Session ID:** {st.session_state.session_id}")
                
                with col2:
                    content_size_mb = len(doc.content) / (1024 * 1024)
                    st.write(f"**Content Size:** {content_size_mb:.2f} MB")
                    st.write(f"**Character Count:** {len(doc.content):,}")
                    
                    # Estimate processing complexity
                    if doc.word_count < 500:
                        complexity = "Low"
                    elif doc.word_count < 2000:
                        complexity = "Medium"
                    else:
                        complexity = "High"
                    st.write(f"**Processing Complexity:** {complexity}")
                        
            except Exception as e:
                self._handle_component_error('document_display', e)
                st.json({"filename": doc.filename, "type": doc.file_type, "words": doc.word_count})
        
        with view_tab4:
            st.markdown("### 📈 Content Analysis")
            try:
                self.document_display_component.render_content_analysis(doc.content)
                
                # Additional analysis
                st.divider()
                st.markdown("#### 🎯 AI Readiness Assessment")
                
                # Assess document for AI processing
                readiness_score = 0
                issues = []
                recommendations = []
                
                if doc.word_count >= 50:
                    readiness_score += 25
                else:
                    issues.append("Document is very short (< 50 words)")
                    recommendations.append("Consider combining with other documents for better AI results")
                
                if doc.word_count <= 10000:
                    readiness_score += 25
                else:
                    issues.append("Document is very long (> 10,000 words)")
                    recommendations.append("AI processing may take longer and cost more")
                
                if len(doc.content.strip()) > 0:
                    readiness_score += 25
                else:
                    issues.append("No readable content found")
                
                if doc.processing_status == 'completed':
                    readiness_score += 25
                else:
                    issues.append("Document processing incomplete")
                
                # Display readiness
                col1, col2 = st.columns(2)
                
                with col1:
                    if readiness_score >= 75:
                        st.success(f"🟢 AI Readiness: {readiness_score}% - Excellent")
                    elif readiness_score >= 50:
                        st.warning(f"🟡 AI Readiness: {readiness_score}% - Good")
                    else:
                        st.error(f"🔴 AI Readiness: {readiness_score}% - Limited")
                
                with col2:
                    if issues:
                        st.markdown("**⚠️ Issues:**")
                        for issue in issues:
                            st.write(f"• {issue}")
                    else:
                        st.success("✅ No issues detected")
                
                if recommendations:
                    st.markdown("**💡 Recommendations:**")
                    for rec in recommendations:
                        st.write(f"• {rec}")
                        
            except Exception as e:
                self._handle_component_error('document_display', e)
                st.write("Content analysis unavailable due to error.")
    
    def _render_ai_tab(self):
        """Render the AWS AI features tab with enhanced integration and error handling."""
        st.header("🤖 AWS AI-Powered Document Analysis")
        
        if not st.session_state.processed_document:
            st.info("👆 Please upload and process a document first.")
            
            # Show AI capabilities preview
            with st.expander("🔍 What can AWS AI do with your documents?"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown("""
                    **📝 AWS Bedrock Summarization**
                    - Generate concise summaries
                    - Extract key points
                    - Create executive summaries
                    - Bullet point highlights
                    - Claude & Titan models
                    """)
                
                with col2:
                    st.markdown("""
                    **❓ Bedrock Question Answering**
                    - Ask specific questions
                    - Get contextual answers
                    - Confidence scoring
                    - Advanced language models
                    """)
                
                with col3:
                    st.markdown("""
                    **🔍 AWS Comprehend + Bedrock**
                    - Extract named entities
                    - Sentiment analysis
                    - Key phrase detection
                    - Structured data extraction
                    """)
            
            return
        
        doc = st.session_state.processed_document
        
        # Check AI service availability
        try:
            ai_status = self.ai_service.get_service_status()
            if not ai_status.get('available', False):
                st.error("🔴 AI service is currently unavailable. Please check your configuration.")
                
                with st.expander("🔧 Configuration Help"):
                    st.markdown("""
                    **To use AWS AI features, you need:**
                    
                    1. **AWS Credentials**: Set your AWS access keys in environment variables
                    2. **AWS Region**: Configure your preferred AWS region
                    3. **Service Access**: Ensure you have access to Bedrock, Comprehend, and Textract
                    4. **Internet Connection**: AWS AI processing requires internet connectivity
                    
                    **Environment Variables:**
                    ```
                    AWS_ACCESS_KEY_ID=your_access_key
                    AWS_SECRET_ACCESS_KEY=your_secret_key
                    AWS_REGION=us-east-1
                    AWS_S3_BUCKET=your-bucket-name
                    ```
                    """)
                return
        except Exception as e:
            st.error(f"🔴 Error checking AI service: {str(e)}")
            return
        
        # Document readiness check
        if doc.word_count == 0:
            st.warning("⚠️ Document appears to have no readable text. AI features may not work properly.")
        elif doc.word_count > 10000:
            st.info("ℹ️ Large document detected. AI processing may take longer than usual.")
        
        # AI features sections with enhanced layout
        st.subheader("🎯 Choose an AI Feature")
        
        # Feature selection tabs
        feature_tab1, feature_tab2, feature_tab3 = st.tabs(["📝 Summarization", "❓ Q&A", "🔍 Extraction"])
        
        with feature_tab1:
            st.markdown("### 📝 Document Summarization")
            st.markdown("Generate intelligent summaries of your document content.")
            
            try:
                self.ai_features_component.render_summary_section(doc)
            except Exception as e:
                st.error(f"❌ Summarization feature error: {str(e)}")
                logger.error(f"Summarization component error: {str(e)}")
                
                if st.session_state.debug_mode:
                    st.code(traceback.format_exc())
        
        with feature_tab2:
            st.markdown("### ❓ Question & Answer")
            st.markdown("Ask questions about your document and get intelligent answers.")
            
            try:
                self.ai_features_component.render_qa_section(doc)
            except Exception as e:
                st.error(f"❌ Q&A feature error: {str(e)}")
                logger.error(f"Q&A component error: {str(e)}")
                
                if st.session_state.debug_mode:
                    st.code(traceback.format_exc())
        
        with feature_tab3:
            st.markdown("### 🔍 Data Extraction")
            st.markdown("Extract structured information and entities from your document.")
            
            try:
                self.ai_features_component.render_extraction_section(doc)
            except Exception as e:
                st.error(f"❌ Extraction feature error: {str(e)}")
                logger.error(f"Extraction component error: {str(e)}")
                
                if st.session_state.debug_mode:
                    st.code(traceback.format_exc())
        
        # AI service status and performance info
        st.divider()
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            try:
                self.ai_features_component.render_ai_status()
            except Exception as e:
                st.error(f"❌ Error displaying AI status: {str(e)}")
        
        with col2:
            # Performance tips
            with st.expander("⚡ Performance Tips"):
                st.markdown("""
                **For better AI performance:**
                
                🚀 **Speed:**
                - Shorter documents process faster
                - Use specific questions for Q&A
                - Choose appropriate summary length
                
                🎯 **Accuracy:**
                - Ensure document text is clear
                - Ask specific, focused questions
                - Use custom extraction prompts
                
                💡 **Tips:**
                - Results are cached for repeated requests
                - Try different AI models for comparison
                - Use debug mode to see detailed info
                """)
        
        # Results summary
        if any([st.session_state.summary_result, st.session_state.qa_history, st.session_state.extraction_result]):
            st.divider()
            st.subheader("📊 AI Results Summary")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.session_state.summary_result:
                    st.metric("📝 Summary", "✅ Generated")
                else:
                    st.metric("📝 Summary", "❌ None")
            
            with col2:
                qa_count = len(st.session_state.qa_history)
                st.metric("❓ Q&A Sessions", f"{qa_count}")
            
            with col3:
                if st.session_state.extraction_result:
                    st.metric("🔍 Extraction", "✅ Completed")
                else:
                    st.metric("🔍 Extraction", "❌ None")
            
            # Bulk export option
            if st.button("📦 Export All AI Results"):
                self._export_ai_results()
    
    def _render_debug_info(self):
        """Render debug information."""
        st.divider()
        st.subheader("🔍 Debug Information")
        
        with st.expander("Session State"):
            # Filter out large content for display
            debug_state = {}
            for key, value in st.session_state.items():
                if key == 'processed_document' and value:
                    debug_state[key] = {
                        'filename': value.filename,
                        'file_type': value.file_type,
                        'word_count': value.word_count,
                        'content_length': len(value.content),
                        'processing_status': value.processing_status
                    }
                elif key in ['summary_result', 'extraction_result'] and value:
                    debug_state[key] = {
                        'result_type': value.result_type,
                        'content_length': len(value.content),
                        'processing_time': value.processing_time,
                        'timestamp': value.timestamp.isoformat()
                    }
                elif key == 'qa_history':
                    debug_state[key] = f"{len(value)} questions"
                else:
                    debug_state[key] = value
            
            st.json(debug_state)
    
    @performance_monitor.time_operation("app_document_processing")
    def _process_uploaded_document(self, uploaded_file):
        """Process the uploaded document with comprehensive error handling and progress tracking."""
        try:
            st.session_state.processing_status = 'processing'
            
            # Create progress tracking
            progress_container = st.container()
            
            with progress_container:
                # Progress bar and status
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Step 1: Validation
                status_text.text("🔍 Validating file...")
                progress_bar.progress(20)
                
                try:
                    # Validate file before processing
                    self.document_service.validate_file(uploaded_file, uploaded_file.name)
                    status_text.text("✅ File validation passed")
                except Exception as e:
                    st.session_state.processing_status = 'error'
                    error_msg = self.error_handler.handle_upload_error(e)
                    st.error(f"❌ File validation failed: {error_msg}")
                    return
                
                # Step 2: Processing
                status_text.text("⚙️ Processing document...")
                progress_bar.progress(40)
                
                try:
                    # Process document using service
                    processed_doc = self.document_service.process_document(
                        uploaded_file,
                        uploaded_file.name
                    )
                    
                    progress_bar.progress(70)
                    status_text.text("📄 Extracting content and metadata...")
                    
                    # Validate processing results
                    if not processed_doc.content or len(processed_doc.content.strip()) == 0:
                        raise ValueError("No readable content found in document")
                    
                    if processed_doc.word_count == 0:
                        st.warning("⚠️ Document appears to have no readable text content")
                    
                    progress_bar.progress(90)
                    status_text.text("💾 Storing processed document...")
                    
                    # Store in session state
                    st.session_state.processed_document = processed_doc
                    st.session_state.processing_status = 'completed'
                    
                    # Optimize session state for large documents
                    session_optimizer.optimize_session_state(st.session_state.session_id)
                    
                    # Clear any previous AI results since we have a new document
                    self._clear_ai_results()
                    
                    progress_bar.progress(100)
                    status_text.text("✅ Document processing completed!")
                    
                    logger.info(f"Document processed successfully: {uploaded_file.name}")
                    
                    # Show success message with document stats
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("📝 Words", f"{processed_doc.word_count:,}")
                    with col2:
                        st.metric("📄 Pages", processed_doc.page_count or "N/A")
                    with col3:
                        st.metric("📁 Type", processed_doc.file_type.upper())
                    
                    st.success("✅ Document processed successfully! You can now view the content and use AI features.")
                    
                    # Auto-switch to document view tab after processing
                    st.info("💡 Switch to the 'Document View' tab to see the extracted content, or 'AI Features' to start analysis.")
                    
                except Exception as e:
                    st.session_state.processing_status = 'error'
                    error_msg = self.error_handler.handle_processing_error(e)
                    st.error(f"❌ Document processing failed: {error_msg}")
                    logger.error(f"Document processing failed: {str(e)}")
                    
                    # Show troubleshooting tips
                    with st.expander("🔧 Troubleshooting Tips"):
                        st.markdown("""
                        **Common issues and solutions:**
                        
                        📄 **PDF Files:**
                        - Ensure the PDF contains selectable text (not scanned images)
                        - Try a different PDF if the file might be corrupted
                        - Check if the PDF is password-protected
                        
                        📝 **Word Documents:**
                        - Make sure you're using .docx format (not .doc)
                        - Verify the document isn't corrupted
                        - Try saving the document again from Word
                        
                        📋 **Text Files:**
                        - Check the file encoding (UTF-8 recommended)
                        - Ensure the file contains readable text
                        - Verify the file isn't empty
                        
                        🔧 **General:**
                        - Try a smaller file if size might be an issue
                        - Check your internet connection
                        - Refresh the page and try again
                        """)
                    
                    return
        
        except Exception as e:
            st.session_state.processing_status = 'error'
            error_msg = f"Unexpected error during document processing: {str(e)}"
            st.error(f"❌ {error_msg}")
            logger.error(f"Unexpected document processing error: {str(e)}")
            
            # Show error details in debug mode
            if st.session_state.debug_mode:
                st.code(traceback.format_exc())
    
    def _clear_all_data(self):
        """Clear all session data."""
        keys_to_clear = [
            'uploaded_file', 'processed_document', 'summary_result',
            'qa_history', 'extraction_result', 'show_full_content',
            'current_page'
        ]
        
        for key in keys_to_clear:
            if key in st.session_state:
                if key == 'qa_history':
                    st.session_state[key] = []
                else:
                    st.session_state[key] = None
        
        st.session_state.processing_status = 'idle'
        logger.info("All session data cleared")
    
    def _clear_ai_results(self):
        """Clear AI processing results."""
        st.session_state.summary_result = None
        st.session_state.qa_history = []
        st.session_state.extraction_result = None
        logger.info("AI results cleared")
    
    def _export_session_data(self):
        """Export current session data."""
        try:
            if not st.session_state.processed_document:
                st.warning("No document data to export.")
                return
            
            doc = st.session_state.processed_document
            
            # Create export data
            export_data = {
                'document': {
                    'filename': doc.filename,
                    'file_type': doc.file_type,
                    'word_count': doc.word_count,
                    'page_count': doc.page_count,
                    'upload_timestamp': doc.upload_timestamp.isoformat(),
                    'processing_status': doc.processing_status
                },
                'ai_results': {
                    'summary': st.session_state.summary_result.content if st.session_state.summary_result else None,
                    'qa_count': len(st.session_state.qa_history),
                    'extraction': st.session_state.extraction_result.content if st.session_state.extraction_result else None
                },
                'session_info': {
                    'session_id': st.session_state.session_id,
                    'export_timestamp': datetime.now().isoformat()
                }
            }
            
            # Create download
            import json
            export_json = json.dumps(export_data, indent=2)
            
            st.download_button(
                "💾 Download Session Data",
                data=export_json,
                file_name=f"session_export_{st.session_state.session_id}.json",
                mime="application/json"
            )
            
            st.success("✅ Session data prepared for download!")
            
        except Exception as e:
            st.error(f"❌ Export failed: {str(e)}")
            logger.error(f"Session export failed: {str(e)}")
    
    def _show_performance_stats(self):
        """Show performance monitoring statistics."""
        try:
            st.subheader("📊 Performance Statistics")
            
            # Get performance report
            report = performance_monitor.get_performance_report()
            
            # System stats
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**System Resources:**")
                system_stats = report.get("system_stats", {})
                if system_stats:
                    st.metric("CPU Usage", f"{system_stats.get('cpu_percent', 0):.1f}%")
                    st.metric("Memory Usage", f"{system_stats.get('memory_percent', 0):.1f}%")
                    st.metric("Disk Usage", f"{system_stats.get('disk_percent', 0):.1f}%")
                else:
                    st.info("System stats not available")
            
            with col2:
                st.markdown("**Application Uptime:**")
                uptime = report.get("uptime", {})
                if uptime:
                    st.metric("Uptime", uptime.get("formatted", "Unknown"))
                
                # Session optimization stats
                session_stats = session_optimizer.get_session_stats()
                st.metric("Session Objects", session_stats.get("total_objects", 0))
                st.metric("Memory Usage", f"{session_stats.get('memory_size_mb', 0):.1f} MB")
            
            # Operation stats
            st.markdown("**Operation Performance:**")
            operation_stats = report.get("operation_stats", {})
            
            if operation_stats:
                # Create performance table
                perf_data = []
                for op_name, stats in operation_stats.items():
                    perf_data.append({
                        "Operation": op_name,
                        "Calls": stats.get("total_calls", 0),
                        "Avg Time (s)": f"{stats.get('avg_time', 0):.3f}",
                        "Success Rate": f"{stats.get('success_rate', 0):.1f}%"
                    })
                
                if perf_data:
                    import pandas as pd
                    df = pd.DataFrame(perf_data)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.info("No operation data available")
            else:
                st.info("No performance data available")
            
            # Performance issues
            issues = report.get("performance_issues", [])
            if issues:
                st.markdown("**Performance Issues:**")
                for issue in issues:
                    st.warning(f"⚠️ {issue.get('description', 'Unknown issue')}")
            else:
                st.success("✅ No performance issues detected")
            
            # AI Service stats
            if hasattr(self, 'ai_service'):
                ai_stats = self.ai_service.get_service_status()
                
                st.markdown("**AI Service Status:**")
                cache_stats = ai_stats.get("cache_stats", {})
                if cache_stats.get("cache_enabled"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Cache Entries", cache_stats.get("memory_entries", 0))
                    with col2:
                        st.metric("Cache Hits", cache_stats.get("total_accesses", 0))
                    with col3:
                        st.metric("Cache TTL", f"{cache_stats.get('cache_ttl', 0)}s")
                else:
                    st.info("Caching is disabled")
            
        except Exception as e:
            st.error(f"Failed to show performance stats: {str(e)}")
            logger.error(f"Performance stats error: {str(e)}")
    
    def _export_ai_results(self):
        """Export all AI processing results."""
        try:
            if not st.session_state.processed_document:
                st.warning("No document available for export.")
                return
            
            doc = st.session_state.processed_document
            export_data = {
                'document_info': {
                    'filename': doc.filename,
                    'file_type': doc.file_type,
                    'word_count': doc.word_count,
                    'processed_at': doc.upload_timestamp.isoformat()
                },
                'ai_results': {}
            }
            
            # Add summary if available
            if st.session_state.summary_result:
                summary = st.session_state.summary_result
                export_data['ai_results']['summary'] = {
                    'content': summary.content,
                    'processing_time': summary.processing_time,
                    'timestamp': summary.timestamp.isoformat(),
                    'metadata': summary.metadata
                }
            
            # Add Q&A history if available
            if st.session_state.qa_history:
                export_data['ai_results']['qa_sessions'] = []
                for qa in st.session_state.qa_history:
                    export_data['ai_results']['qa_sessions'].append({
                        'question': qa['question'],
                        'answer': qa['answer'],
                        'confidence': qa.get('confidence'),
                        'timestamp': qa['timestamp'].isoformat() if isinstance(qa['timestamp'], datetime) else qa['timestamp'],
                        'processing_time': qa.get('processing_time')
                    })
            
            # Add extraction results if available
            if st.session_state.extraction_result:
                extraction = st.session_state.extraction_result
                export_data['ai_results']['extraction'] = {
                    'content': extraction.content,
                    'processing_time': extraction.processing_time,
                    'timestamp': extraction.timestamp.isoformat(),
                    'metadata': extraction.metadata
                }
            
            # Create download
            import json
            export_json = json.dumps(export_data, indent=2)
            
            st.download_button(
                "📦 Download AI Results",
                data=export_json,
                file_name=f"ai_results_{doc.filename}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
            
            st.success("✅ AI results prepared for download!")
            
        except Exception as e:
            st.error(f"❌ AI results export failed: {str(e)}")
            logger.error(f"AI results export failed: {str(e)}")
    
    def _handle_component_error(self, component_name: str, error: Exception):
        """Handle component-specific errors with user-friendly messages."""
        error_messages = {
            'file_upload': "There was an issue with the file upload component. Please refresh the page and try again.",
            'document_display': "There was an issue displaying the document. The document data may be corrupted.",
            'ai_features': "There was an issue with the AI features. Please check your AI service configuration.",
            'document_service': "There was an issue processing the document. Please check the file format and try again.",
            'ai_service': "There was an issue with the AI service. Please check your API configuration and try again."
        }
        
        user_message = error_messages.get(component_name, f"There was an issue with the {component_name} component.")
        
        st.error(f"❌ {user_message}")
        
        # Log detailed error
        logger.error(f"{component_name} error: {str(error)}")
        
        # Show debug info if enabled
        if st.session_state.debug_mode:
            with st.expander(f"🔍 {component_name} Error Details"):
                st.code(f"Error: {str(error)}")
                st.code(traceback.format_exc())
        
        # Provide recovery suggestions
        with st.expander("🔧 Recovery Suggestions"):
            if component_name == 'file_upload':
                st.markdown("""
                **Try these steps:**
                1. Refresh the page (F5)
                2. Check if the file is corrupted
                3. Try a different file format
                4. Ensure file size is under the limit
                """)
            elif component_name == 'ai_features':
                st.markdown("""
                **Try these steps:**
                1. Check your internet connection
                2. Verify API key configuration
                3. Try a different AI model
                4. Wait a moment and try again
                """)
            else:
                st.markdown("""
                **Try these steps:**
                1. Refresh the page (F5)
                2. Clear your browser cache
                3. Try again with a different file
                4. Contact support if the issue persists
                """)
    
    def _validate_session_state(self):
        """Validate session state integrity and fix common issues."""
        try:
            # Check for corrupted document data
            if st.session_state.processed_document:
                doc = st.session_state.processed_document
                if not hasattr(doc, 'filename') or not hasattr(doc, 'content'):
                    logger.warning("Corrupted document data detected, clearing...")
                    st.session_state.processed_document = None
                    st.session_state.processing_status = 'idle'
            
            # Check for invalid AI results
            if st.session_state.summary_result:
                if not hasattr(st.session_state.summary_result, 'content'):
                    logger.warning("Corrupted summary result detected, clearing...")
                    st.session_state.summary_result = None
            
            if st.session_state.extraction_result:
                if not hasattr(st.session_state.extraction_result, 'content'):
                    logger.warning("Corrupted extraction result detected, clearing...")
                    st.session_state.extraction_result = None
            
            # Ensure QA history is a list
            if not isinstance(st.session_state.qa_history, list):
                logger.warning("Invalid QA history format detected, resetting...")
                st.session_state.qa_history = []
            
            # Validate processing status
            valid_statuses = ['idle', 'processing', 'completed', 'error']
            if st.session_state.processing_status not in valid_statuses:
                logger.warning(f"Invalid processing status: {st.session_state.processing_status}, resetting...")
                st.session_state.processing_status = 'idle'
            
        except Exception as e:
            logger.error(f"Session state validation error: {str(e)}")
            # Reset to safe state
            self._clear_all_data()


def main():
    """Main application entry point."""
    try:
        app = DocumentProcessingApp()
        app.run()
    except Exception as e:
        st.error(f"❌ Critical Application Error: {str(e)}")
        logger.critical(f"Critical application error: {str(e)}")
        if st.checkbox("Show full error trace"):
            st.code(traceback.format_exc())


if __name__ == "__main__":
    main()