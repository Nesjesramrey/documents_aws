"""
AI features component for the document processing application.
Provides UI for AWS-based AI functionality (Textract, Bedrock, Comprehend).
"""

import streamlit as st
from typing import Dict, Any, List, Optional
import time
import json
from datetime import datetime

from models.document_models import ProcessedDocument
from services.aws_idp_service import AWSIntelligentDocumentProcessing, IDPProcessingOptions, IDPResult
from services.ai_service import AWSAIService, SummaryOptions, QAOptions, ExtractionOptions
from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger


logger = get_logger(__name__)


class AIFeaturesComponent:
    """Component for AWS-based AI features."""
    
    def __init__(self):
        """Initialize the AI features component."""
        self.ai_service = AWSAIService()
        self.aws_idp_service = AWSIntelligentDocumentProcessing()
        self.error_handler = ErrorHandler()
        
        # Check service availability
        self.service_status = self.aws_idp_service.get_service_status()
    
    def render_summary_section(self, document: ProcessedDocument) -> None:
        """
        Render the document summarization section using AWS Bedrock.
        
        Args:
            document: The processed document to summarize
        """
        st.subheader("📝 Document Summary")
        
        # Summary options
        col1, col2 = st.columns([3, 1])
        
        with col1:
            summary_type = st.selectbox(
                "Summary Type",
                ["standard", "executive", "bullet"],
                format_func=lambda x: x.title(),
                help="Choose the type of summary you want to generate"
            )
        
        with col2:
            max_length = st.slider(
                "Max Length (words)",
                min_value=50,
                max_value=500,
                value=200,
                step=50,
                help="Maximum number of words in the summary"
            )
        
        # Generate summary button
        if st.button("🚀 Generate Summary", type="primary"):
            try:
                with st.spinner("Generating summary using AWS Bedrock..."):
                    options = SummaryOptions(
                        summary_type=summary_type,
                        max_length=max_length
                    )
                    
                    result = self.ai_service.generate_summary(document, options)
                    
                    # Store result in session state
                    st.session_state.summary_result = result
                    
                    # Display result
                    if "Error generating summary" not in result.summary:
                        st.success("✅ Summary generated successfully!")
                        
                        # Show summary
                        st.markdown("### Summary")
                        st.write(result.summary)
                        
                        # Show metadata
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Words", result.word_count)
                        with col2:
                            st.metric("Processing Time", f"{result.processing_time:.2f}s")
                        with col3:
                            st.metric("Model", result.model_used.split('.')[-1])
                        
                        # Show compression ratio
                        if result.metadata and 'compression_ratio' in result.metadata:
                            compression = result.metadata['compression_ratio']
                            st.info(f"📊 Compression ratio: {compression:.1%} of original length")
                    else:
                        st.error(f"❌ {result.summary}")
                        
            except Exception as e:
                st.error(f"❌ Summary generation failed: {str(e)}")
                logger.error(f"Summary generation error: {str(e)}")
    
    def render_qa_section(self, document: ProcessedDocument) -> None:
        """
        Render the question answering section using AWS Bedrock.
        
        Args:
            document: The processed document to query
        """
        st.subheader("❓ Question & Answer")
        
        # Q&A interface
        question = st.text_input(
            "Ask a question about the document:",
            placeholder="What is the main topic of this document?",
            help="Enter your question about the document content"
        )
        
        # QA options
        with st.expander("⚙️ Advanced Options"):
            qa_type = st.selectbox(
                "Answer Type",
                ["standard", "confidence"],
                format_func=lambda x: x.title(),
                help="Standard or with confidence scoring"
            )
            
            max_context = st.slider(
                "Max Context Length",
                min_value=500,
                max_value=5000,
                value=2000,
                step=500,
                help="Maximum characters to use as context"
            )
        
        # Answer question button
        if st.button("🔍 Answer Question", type="primary", disabled=not question):
            try:
                with st.spinner("Finding answer using AWS Bedrock..."):
                    options = QAOptions(
                        qa_type=qa_type,
                        max_context_length=max_context
                    )
                    
                    result = self.ai_service.answer_question(document, question, options)
                    
                    # Store result in session state
                    if 'qa_results' not in st.session_state:
                        st.session_state.qa_results = []
                    st.session_state.qa_results.append(result)
                    
                    # Display result
                    if "Error answering question" not in result.answer:
                        st.success("✅ Answer found!")
                        
                        # Show Q&A
                        st.markdown("### Answer")
                        st.write(result.answer)
                        
                        # Show metadata
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Processing Time", f"{result.processing_time:.2f}s")
                        with col2:
                            st.metric("Model", result.model_used.split('.')[-1])
                        
                        # Show context used
                        if result.context_used:
                            with st.expander("📄 Context Used"):
                                st.text(result.context_used)
                    else:
                        st.error(f"❌ {result.answer}")
                        
            except Exception as e:
                st.error(f"❌ Question answering failed: {str(e)}")
                logger.error(f"Q&A error: {str(e)}")
        
        # Show Q&A history
        if hasattr(st.session_state, 'qa_results') and st.session_state.qa_results:
            st.markdown("### Q&A History")
            for i, qa_result in enumerate(reversed(st.session_state.qa_results[-5:])):  # Show last 5
                with st.expander(f"Q{len(st.session_state.qa_results)-i}: {qa_result.question[:50]}..."):
                    st.write(f"**Q:** {qa_result.question}")
                    st.write(f"**A:** {qa_result.answer}")
                    st.caption(f"Answered in {qa_result.processing_time:.2f}s")
    
    def render_extraction_section(self, document: ProcessedDocument) -> None:
        """
        Render the data extraction section using AWS services.
        
        Args:
            document: The processed document to extract data from
        """
        st.subheader("🔍 Data Extraction")
        
        # Extraction options
        col1, col2 = st.columns(2)
        
        with col1:
            extraction_type = st.selectbox(
                "Extraction Type",
                ["entities", "structured", "financial"],
                format_func=lambda x: x.title(),
                help="Type of data to extract"
            )
            
            output_format = st.selectbox(
                "Output Format",
                ["json", "csv"],
                help="Format for the extracted data"
            )
        
        with col2:
            use_comprehend = st.checkbox(
                "Use Amazon Comprehend",
                value=True,
                help="Use Comprehend for NLP analysis"
            )
            
            use_bedrock = st.checkbox(
                "Use Amazon Bedrock",
                value=True,
                help="Use Bedrock for LLM-based extraction"
            )
        
        # Extract data button
        if st.button("🔬 Extract Data", type="primary"):
            try:
                with st.spinner("Extracting data using AWS services..."):
                    options = ExtractionOptions(
                        extraction_type=extraction_type,
                        output_format=output_format,
                        use_comprehend=use_comprehend,
                        use_bedrock=use_bedrock
                    )
                    
                    result = self.ai_service.extract_data(document, options)
                    
                    # Store result in session state
                    st.session_state.extraction_result = result
                    
                    # Display result
                    if "error" not in result.extracted_data or len(result.extracted_data) > 1:
                        st.success("✅ Data extraction completed!")
                        
                        # Show extraction summary
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Processing Time", f"{result.processing_time:.2f}s")
                        with col2:
                            st.metric("Services Used", len(result.services_used))
                        with col3:
                            st.metric("Data Items", len(result.extracted_data))
                        
                        # Show extracted data
                        st.markdown("### Extracted Data")
                        
                        # Display by service
                        for service in result.services_used:
                            if service == "comprehend":
                                self._display_comprehend_extraction(result.extracted_data)
                            elif service == "bedrock":
                                self._display_bedrock_extraction(result.extracted_data, extraction_type)
                        
                        # Download option
                        if output_format == "json":
                            json_str = json.dumps(result.extracted_data, indent=2, default=str)
                            st.download_button(
                                label="📥 Download JSON",
                                data=json_str,
                                file_name=f"extracted_data_{int(time.time())}.json",
                                mime="application/json"
                            )
                    else:
                        st.error(f"❌ Data extraction failed: {result.extracted_data.get('error', 'Unknown error')}")
                        
            except Exception as e:
                st.error(f"❌ Data extraction failed: {str(e)}")
                logger.error(f"Data extraction error: {str(e)}")
    
    def _display_comprehend_extraction(self, data: Dict[str, Any]) -> None:
        """Display Comprehend extraction results."""
        if 'comprehend_entities' in data:
            st.markdown("#### Amazon Comprehend - Entities")
            entities_data = data['comprehend_entities']
            entities_by_type = entities_data.get('entities_by_type', {})
            
            for entity_type, entities in entities_by_type.items():
                if entities:
                    st.write(f"**{entity_type}:**")
                    for entity in entities[:10]:  # Show first 10
                        st.write(f"• {entity['text']} (confidence: {entity['score']:.2f})")
        
        if 'sentiment' in data:
            st.markdown("#### Sentiment Analysis")
            sentiment_data = data['sentiment']
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Sentiment", sentiment_data.get('sentiment', 'Unknown'))
            with col2:
                st.metric("Positive", f"{sentiment_data.get('positive_score', 0):.2f}")
            with col3:
                st.metric("Negative", f"{sentiment_data.get('negative_score', 0):.2f}")
            with col4:
                st.metric("Neutral", f"{sentiment_data.get('neutral_score', 0):.2f}")
        
        if 'key_phrases' in data:
            st.markdown("#### Key Phrases")
            phrases_data = data['key_phrases']
            top_phrases = phrases_data.get('top_phrases', [])
            for phrase in top_phrases[:10]:
                st.write(f"• {phrase}")
    
    def _display_bedrock_extraction(self, data: Dict[str, Any], extraction_type: str) -> None:
        """Display Bedrock extraction results."""
        if extraction_type == "entities" and 'bedrock_entities' in data:
            st.markdown("#### Amazon Bedrock - Entities")
            try:
                entities = json.loads(data['bedrock_entities']) if isinstance(data['bedrock_entities'], str) else data['bedrock_entities']
                for entity_type, entity_list in entities.items():
                    if entity_list:
                        st.write(f"**{entity_type.title()}:**")
                        for entity in entity_list:
                            st.write(f"• {entity}")
            except:
                st.text(data['bedrock_entities'])
        
        elif extraction_type == "structured" and 'structured_data' in data:
            st.markdown("#### Structured Data")
            st.json(data['structured_data'])
        
        elif extraction_type == "financial" and 'financial_data' in data:
            st.markdown("#### Financial Data")
            st.json(data['financial_data'])
    
    def render_aws_idp_section(self, file_path: str) -> None:
        """
        Render the main AWS IDP section.
        
        Args:
            file_path: Path to the document file to process
        """
        st.header("🔸 AWS Intelligent Document Processing")
        
        # Service status indicator
        self._render_service_status()
        
        if not self._check_services_available():
            st.warning("⚠️ AWS IDP services are not fully configured. Please check your AWS credentials and settings.")
            self._render_configuration_help()
            return
        
        # AWS IDP options
        options = self._render_processing_options()
        
        # Processing buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🚀 Process with AWS IDP", type="primary"):
                self._process_document_with_aws_idp(file_path, options)
        
        with col2:
            if st.button("🧪 Test AWS Services"):
                self._test_aws_services()
        
        with col3:
            if st.button("📊 Service Status"):
                self._show_detailed_status()
    
    def _render_service_status(self) -> None:
        """Render AWS services status indicators."""
        st.subheader("Service Status")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            textract_status = self.service_status['service_tests'].get('textract', False)
            st.metric(
                "Textract",
                "✅ Active" if textract_status else "❌ Inactive",
                delta="OCR Processing"
            )
        
        with col2:
            bedrock_status = self.service_status['service_tests'].get('bedrock', False)
            st.metric(
                "Bedrock",
                "✅ Active" if bedrock_status else "❌ Inactive",
                delta="LLM Analysis"
            )
        
        with col3:
            comprehend_status = self.service_status['service_tests'].get('comprehend', False)
            st.metric(
                "Comprehend",
                "✅ Active" if comprehend_status else "❌ Inactive",
                delta="NLP Analysis"
            )
        
        with col4:
            s3_status = self.service_status['service_tests'].get('s3', False)
            st.metric(
                "S3",
                "✅ Active" if s3_status else "❌ Inactive",
                delta="Cloud Storage"
            )
    
    def _render_processing_options(self) -> IDPProcessingOptions:
        """Render processing options and return the configuration."""
        st.subheader("Processing Options")
        
        # Service selection
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**AWS Services**")
            use_textract = st.checkbox(
                "Use AWS Textract (OCR)",
                value=settings.USE_AWS_TEXTRACT,
                help="Extract text from documents using AWS Textract OCR"
            )
            
            use_bedrock = st.checkbox(
                "Use Amazon Bedrock (LLM)",
                value=settings.USE_AWS_BEDROCK,
                help="Analyze documents using Amazon Bedrock LLMs"
            )
            
            use_comprehend = st.checkbox(
                "Use Amazon Comprehend (NLP)",
                value=settings.USE_AWS_COMPREHEND,
                help="Perform NLP analysis using Amazon Comprehend"
            )
            
            use_s3 = st.checkbox(
                "Use S3 Storage",
                value=bool(settings.AWS_S3_BUCKET),
                help="Store documents in Amazon S3"
            )
        
        with col2:
            st.markdown("**Processing Features**")
            
            # Textract features
            if use_textract:
                textract_features = st.multiselect(
                    "Textract Features",
                    ["TABLES", "FORMS"],
                    default=settings.AWS_TEXTRACT_FEATURES,
                    help="Additional features to extract with Textract"
                )
            else:
                textract_features = []
            
            # Bedrock features
            if use_bedrock:
                generate_summary = st.checkbox("Generate Summary", value=True)
                extract_entities = st.checkbox("Extract Entities", value=True)
                
                # Custom questions
                custom_questions = st.text_area(
                    "Custom Questions (one per line)",
                    help="Enter questions you want answered about the document"
                )
                questions_list = [q.strip() for q in custom_questions.split('\n') if q.strip()] if custom_questions else []
            else:
                generate_summary = False
                extract_entities = False
                questions_list = []
            
            # Comprehend features
            if use_comprehend:
                analyze_sentiment = st.checkbox("Analyze Sentiment", value=True)
                detect_entities = st.checkbox("Detect Entities", value=True)
                detect_key_phrases = st.checkbox("Detect Key Phrases", value=True)
                detect_language = st.checkbox("Detect Language", value=True)
            else:
                analyze_sentiment = False
                detect_entities = False
                detect_key_phrases = False
                detect_language = False
        
        # Advanced options
        with st.expander("Advanced Options"):
            col1, col2 = st.columns(2)
            
            with col1:
                bedrock_model = st.selectbox(
                    "Bedrock Model",
                    [
                        "anthropic.claude-3-sonnet-20240229-v1:0",
                        "anthropic.claude-3-haiku-20240307-v1:0",
                        "anthropic.claude-v2:1",
                        "amazon.titan-text-express-v1"
                    ],
                    index=0,
                    help="Select the Bedrock model to use"
                )
                
                async_processing = st.checkbox(
                    "Async Processing",
                    value=False,
                    help="Use asynchronous processing for large documents"
                )
            
            with col2:
                include_raw_responses = st.checkbox(
                    "Include Raw Responses",
                    value=False,
                    help="Include raw AWS API responses in results"
                )
                
                cleanup_temp_files = st.checkbox(
                    "Cleanup Temp Files",
                    value=True,
                    help="Automatically cleanup temporary files"
                )
        
        return IDPProcessingOptions(
            use_textract=use_textract,
            use_bedrock=use_bedrock,
            use_comprehend=use_comprehend,
            use_s3_storage=use_s3,
            textract_features=textract_features,
            async_processing=async_processing,
            bedrock_model_id=bedrock_model,
            generate_summary=generate_summary,
            extract_entities=extract_entities,
            answer_questions=questions_list,
            analyze_sentiment=analyze_sentiment,
            detect_entities=detect_entities,
            detect_key_phrases=detect_key_phrases,
            detect_language=detect_language,
            include_raw_responses=include_raw_responses,
            cleanup_temp_files=cleanup_temp_files
        )
    
    def _process_document_with_aws_idp(self, file_path: str, options: IDPProcessingOptions) -> None:
        """Process document with AWS IDP."""
        try:
            with st.spinner("Processing document with AWS IDP..."):
                start_time = time.time()
                
                # Process the document
                result = self.aws_idp_service.process_document(file_path, options)
                
                processing_time = time.time() - start_time
                
                # Store result in session state
                st.session_state.aws_idp_result = result
                
                # Show success message
                st.success(f"✅ AWS IDP processing completed in {processing_time:.2f} seconds!")
                
                # Display results
                self._display_idp_results(result)
                
        except Exception as e:
            logger.error(f"AWS IDP processing failed: {str(e)}")
            st.error(f"❌ AWS IDP processing failed: {str(e)}")
    
    def _display_idp_results(self, result: IDPResult) -> None:
        """Display AWS IDP processing results."""
        st.subheader("📊 AWS IDP Results")
        
        # Processing summary
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Processing Time", f"{result.processing_time:.2f}s")
        
        with col2:
            services_used = len(result.metadata.get('services_used', []))
            st.metric("Services Used", services_used)
        
        with col3:
            error_count = len(result.errors)
            st.metric("Errors", error_count, delta="Issues" if error_count > 0 else "Clean")
        
        # Show errors if any
        if result.errors:
            st.error("⚠️ Processing Errors:")
            for error in result.errors:
                st.write(f"• {error}")
        
        # Tabbed results display
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📄 Textract", "🤖 Bedrock", "🧠 Comprehend", "☁️ S3", "📋 Raw Data"
        ])
        
        with tab1:
            self._display_textract_results(result.textract_data)
        
        with tab2:
            self._display_bedrock_results(result.bedrock_data)
        
        with tab3:
            self._display_comprehend_results(result.comprehend_data)
        
        with tab4:
            self._display_s3_results(result.s3_data)
        
        with tab5:
            self._display_raw_data(result)
    
    def _display_textract_results(self, textract_data: Optional[Dict[str, Any]]) -> None:
        """Display Textract results."""
        if not textract_data:
            st.info("No Textract data available")
            return
        
        st.subheader("AWS Textract Results")
        
        # Text extraction summary
        text_length = textract_data.get('text_length', 0)
        st.metric("Extracted Text Length", f"{text_length:,} characters")
        
        # Extracted text
        extracted_text = textract_data.get('text', '')
        if extracted_text:
            st.text_area("Extracted Text", extracted_text, height=200)
        
        # Tables if available
        if 'tables' in textract_data and textract_data['tables']:
            st.subheader("Extracted Tables")
            for i, table in enumerate(textract_data['tables']):
                st.write(f"**Table {i+1}** (Confidence: {table.get('confidence', 0):.2f})")
                if table.get('rows'):
                    st.dataframe(table['rows'])
        
        # Forms if available
        if 'forms' in textract_data and textract_data['forms']:
            st.subheader("Extracted Forms")
            st.json(textract_data['forms'])
        
        # Metadata
        if 'metadata' in textract_data:
            with st.expander("Textract Metadata"):
                st.json(textract_data['metadata'])
    
    def _display_bedrock_results(self, bedrock_data: Optional[Dict[str, Any]]) -> None:
        """Display Bedrock results."""
        if not bedrock_data:
            st.info("No Bedrock data available")
            return
        
        st.subheader("Amazon Bedrock Results")
        
        # Summary
        if 'summary' in bedrock_data:
            st.subheader("Document Summary")
            summary_data = bedrock_data['summary']
            st.write(summary_data.get('text', ''))
            st.caption(f"Word count: {summary_data.get('word_count', 0)}")
        
        # Entities
        if 'entities' in bedrock_data:
            st.subheader("Extracted Entities")
            entities = bedrock_data['entities']
            if isinstance(entities, dict):
                for entity_type, entity_list in entities.items():
                    if entity_list:
                        st.write(f"**{entity_type.title()}:**")
                        for entity in entity_list:
                            st.write(f"• {entity}")
            else:
                st.json(entities)
        
        # Q&A Results
        if 'qa_results' in bedrock_data:
            st.subheader("Question & Answer")
            for qa in bedrock_data['qa_results']:
                st.write(f"**Q:** {qa['question']}")
                st.write(f"**A:** {qa['answer']}")
                st.divider()
        
        # Errors
        if bedrock_data.get('errors'):
            st.error("Bedrock Processing Errors:")
            for error in bedrock_data['errors']:
                st.write(f"• {error}")
    
    def _display_comprehend_results(self, comprehend_data: Optional[Dict[str, Any]]) -> None:
        """Display Comprehend results."""
        if not comprehend_data:
            st.info("No Comprehend data available")
            return
        
        st.subheader("Amazon Comprehend Results")
        
        # Language detection
        if 'language' in comprehend_data:
            lang_data = comprehend_data['language']
            dominant_lang = lang_data.get('dominant_language', {})
            if dominant_lang:
                st.metric(
                    "Detected Language",
                    dominant_lang.get('LanguageCode', 'Unknown'),
                    delta=f"Confidence: {dominant_lang.get('Score', 0):.2f}"
                )
        
        # Sentiment analysis
        if 'sentiment' in comprehend_data:
            sentiment_data = comprehend_data['sentiment']
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Sentiment", sentiment_data.get('sentiment', 'Unknown'))
            
            with col2:
                st.metric("Positive", f"{sentiment_data.get('positive_score', 0):.2f}")
            
            with col3:
                st.metric("Negative", f"{sentiment_data.get('negative_score', 0):.2f}")
            
            with col4:
                st.metric("Neutral", f"{sentiment_data.get('neutral_score', 0):.2f}")
        
        # Entities
        if 'entities' in comprehend_data:
            st.subheader("Detected Entities")
            entities_data = comprehend_data['entities']
            entities_by_type = entities_data.get('entities_by_type', {})
            
            for entity_type, entities in entities_by_type.items():
                if entities:
                    st.write(f"**{entity_type}:**")
                    for entity in entities[:10]:  # Show first 10
                        st.write(f"• {entity['text']} (confidence: {entity['score']:.2f})")
        
        # Key phrases
        if 'key_phrases' in comprehend_data:
            st.subheader("Key Phrases")
            phrases_data = comprehend_data['key_phrases']
            top_phrases = phrases_data.get('top_phrases', [])
            
            for phrase in top_phrases[:15]:  # Show top 15
                st.write(f"• {phrase}")
        
        # Errors
        if comprehend_data.get('errors'):
            st.error("Comprehend Processing Errors:")
            for error in comprehend_data['errors']:
                st.write(f"• {error}")
    
    def _display_s3_results(self, s3_data: Optional[Dict[str, Any]]) -> None:
        """Display S3 results."""
        if not s3_data:
            st.info("No S3 data available")
            return
        
        st.subheader("Amazon S3 Results")
        
        if s3_data.get('success'):
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("Bucket", s3_data.get('bucket', 'Unknown'))
                st.metric("File Size", f"{s3_data.get('size', 0):,} bytes")
            
            with col2:
                st.metric("Upload Time", f"{s3_data.get('upload_time', 0):.2f}s")
                if s3_data.get('url'):
                    st.write(f"**URL:** {s3_data['url'][:50]}...")
        else:
            st.error(f"S3 upload failed: {s3_data.get('error', 'Unknown error')}")
    
    def _display_raw_data(self, result: IDPResult) -> None:
        """Display raw processing data."""
        st.subheader("Raw Processing Data")
        
        # Convert result to dictionary for display
        raw_data = {
            'document_info': result.document_info,
            'textract_data': result.textract_data,
            'bedrock_data': result.bedrock_data,
            'comprehend_data': result.comprehend_data,
            's3_data': result.s3_data,
            'processing_time': result.processing_time,
            'errors': result.errors,
            'metadata': result.metadata
        }
        
        st.json(raw_data)
        
        # Download option
        if st.button("📥 Download Results as JSON"):
            json_str = json.dumps(raw_data, indent=2, default=str)
            st.download_button(
                label="Download JSON",
                data=json_str,
                file_name=f"aws_idp_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
    
    def _test_aws_services(self) -> None:
        """Test all AWS services connectivity."""
        with st.spinner("Testing AWS services..."):
            test_results = self.aws_idp_service.test_all_services()
        
        st.subheader("🧪 Service Test Results")
        
        for service, status in test_results.items():
            if service == 'overall':
                continue
            
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{service.title()}**")
            with col2:
                if status:
                    st.success("✅ Connected")
                else:
                    st.error("❌ Failed")
        
        # Overall status
        if test_results.get('overall'):
            st.success("🎉 All AWS services are working correctly!")
        else:
            st.warning("⚠️ Some AWS services are not available. Check your configuration.")
    
    def _show_detailed_status(self) -> None:
        """Show detailed service status."""
        st.subheader("📊 Detailed Service Status")
        
        status = self.aws_idp_service.get_service_status()
        
        # Configuration
        st.write("**Configuration:**")
        config = status['configuration']
        
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"• Region: {config['region']}")
            st.write(f"• S3 Bucket: {config['s3_bucket'] or 'Not configured'}")
            st.write(f"• Bedrock Model: {config['bedrock_model']}")
        
        with col2:
            st.write(f"• Textract: {'Enabled' if config['textract_enabled'] else 'Disabled'}")
            st.write(f"• Bedrock: {'Enabled' if config['bedrock_enabled'] else 'Disabled'}")
            st.write(f"• Comprehend: {'Enabled' if config['comprehend_enabled'] else 'Disabled'}")
        
        # Features
        st.write("**Available Features:**")
        features = status['features']
        
        for feature, available in features.items():
            icon = "✅" if available else "❌"
            st.write(f"{icon} {feature.replace('_', ' ').title()}")
        
        # Raw status
        with st.expander("Raw Status Data"):
            st.json(status)
    
    def _check_services_available(self) -> bool:
        """Check if any AWS services are available."""
        tests = self.service_status.get('service_tests', {})
        return any(tests.values())
    
    def _render_configuration_help(self) -> None:
        """Render configuration help."""
        st.subheader("🔧 Configuration Help")
        
        st.markdown("""
        To use AWS IDP features, you need to configure the following:
        
        **AWS Credentials:**
        - Set `AWS_ACCESS_KEY_ID` environment variable
        - Set `AWS_SECRET_ACCESS_KEY` environment variable
        - Set `AWS_REGION` environment variable (default: us-east-1)
        
        **Service Configuration:**
        - Set `USE_AWS_TEXTRACT=true` to enable Textract
        - Set `USE_AWS_BEDROCK=true` to enable Bedrock
        - Set `USE_AWS_COMPREHEND=true` to enable Comprehend
        - Set `AWS_S3_BUCKET=your-bucket-name` for S3 storage
        
        **Example .env file:**
        ```
        AWS_ACCESS_KEY_ID=your_access_key
        AWS_SECRET_ACCESS_KEY=your_secret_key
        AWS_REGION=us-east-1
        AWS_S3_BUCKET=my-document-bucket
        USE_AWS_TEXTRACT=true
        USE_AWS_BEDROCK=true
        USE_AWS_COMPREHEND=true
        ```
        """)
    
    def render_quick_aws_pipeline(self, file_path: str) -> None:
        """
        Render a quick AWS IDP pipeline button.
        This matches the user's example usage pattern.
        """
        st.subheader("🚀 Quick AWS IDP Pipeline")
        
        if st.button("Process with AWS IDP Pipeline", type="primary"):
            try:
                with st.spinner("Running AWS IDP pipeline..."):
                    # Use the basic pipeline that matches user's example
                    result = self.aws_idp_service.create_basic_pipeline(file_path)
                    
                    # Store in session state
                    st.session_state.aws_idp_result = result
                    
                    st.success("✅ AWS IDP pipeline completed!")
                    
                    # Quick results display
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if result.textract_data:
                            text_length = result.textract_data.get('text_length', 0)
                            st.metric("Text Extracted", f"{text_length:,} chars")
                    
                    with col2:
                        if result.bedrock_data and 'summary' in result.bedrock_data:
                            summary_words = result.bedrock_data['summary'].get('word_count', 0)
                            st.metric("Summary Words", summary_words)
                    
                    with col3:
                        if result.comprehend_data and 'sentiment' in result.comprehend_data:
                            sentiment = result.comprehend_data['sentiment'].get('sentiment', 'Unknown')
                            st.metric("Sentiment", sentiment)
                    
                    # Show basic results
                    if result.textract_data and result.textract_data.get('text'):
                        st.text_area("Extracted Text Preview", 
                                   result.textract_data['text'][:500] + "..." if len(result.textract_data['text']) > 500 else result.textract_data['text'],
                                   height=150)
                    
                    if result.bedrock_data and 'summary' in result.bedrock_data:
                        st.markdown("**Summary:**")
                        st.write(result.bedrock_data['summary']['text'])
                    
            except Exception as e:
                logger.error(f"Quick AWS IDP pipeline failed: {str(e)}")
                st.error(f"❌ Pipeline failed: {str(e)}")


# Global AI features component instance
ai_features_component = AIFeaturesComponent()