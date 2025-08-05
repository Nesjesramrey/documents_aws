"""
AWS Intelligent Document Processing (IDP) service that coordinates all AWS services.
This is the main service that implements the AWS IDP pipeline similar to the user's example.
"""
import json
import time
import os
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from datetime import datetime
import hashlib

from processors.aws_textract_processor import TextractProcessor
from ai.bedrock_integration import BedrockManager
from services.aws_comprehend_service import ComprehendService
from services.aws_s3_storage import S3StorageService
from models.document_models import ProcessedDocument
from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger
from utils.performance_monitor import performance_monitor


logger = get_logger(__name__)


@dataclass
class IDPProcessingOptions:
    """Options for AWS IDP processing."""
    use_textract: bool = True
    use_bedrock: bool = True
    use_comprehend: bool = True
    use_s3_storage: bool = True
    
    # Textract options
    textract_features: List[str] = None
    async_processing: bool = False
    
    # Bedrock options
    bedrock_model_id: Optional[str] = None
    generate_summary: bool = True
    extract_entities: bool = True
    answer_questions: List[str] = None
    
    # Comprehend options
    analyze_sentiment: bool = True
    detect_entities: bool = True
    detect_key_phrases: bool = True
    detect_language: bool = True
    
    # Output options
    include_raw_responses: bool = False
    save_to_s3: bool = True
    cleanup_temp_files: bool = True


@dataclass
class IDPResult:
    """Result of AWS IDP processing."""
    document_info: Dict[str, Any]
    textract_data: Optional[Dict[str, Any]] = None
    bedrock_data: Optional[Dict[str, Any]] = None
    comprehend_data: Optional[Dict[str, Any]] = None
    s3_data: Optional[Dict[str, Any]] = None
    processing_time: float = 0.0
    errors: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.metadata is None:
            self.metadata = {}


class AWSIntelligentDocumentProcessing:
    """
    AWS Intelligent Document Processing service that coordinates all AWS AI services.
    This implements the AWS IDP pipeline similar to the user's example.
    """
    
    def __init__(self):
        """Initialize AWS IDP service."""
        self.error_handler = ErrorHandler()
        
        # Initialize AWS services
        self._textract_processor = None
        self._bedrock_manager = None
        self._comprehend_service = None
        self._s3_storage = None
        
        # Service availability flags
        self.textract_available = settings.USE_AWS_TEXTRACT
        self.bedrock_available = settings.USE_AWS_BEDROCK
        self.comprehend_available = settings.USE_AWS_COMPREHEND
        self.s3_available = bool(settings.AWS_S3_BUCKET)
        
        logger.info("AWS IDP Service initialized")
        logger.info(f"Available services: Textract={self.textract_available}, "
                   f"Bedrock={self.bedrock_available}, Comprehend={self.comprehend_available}, "
                   f"S3={self.s3_available}")
    
    @property
    def textract_processor(self) -> TextractProcessor:
        """Lazy initialization of Textract processor."""
        if self._textract_processor is None:
            self._textract_processor = TextractProcessor()
        return self._textract_processor
    
    @property
    def bedrock_manager(self) -> BedrockManager:
        """Lazy initialization of Bedrock manager."""
        if self._bedrock_manager is None:
            self._bedrock_manager = BedrockManager()
        return self._bedrock_manager
    
    @property
    def comprehend_service(self) -> ComprehendService:
        """Lazy initialization of Comprehend service."""
        if self._comprehend_service is None:
            self._comprehend_service = ComprehendService()
        return self._comprehend_service
    
    @property
    def s3_storage(self) -> S3StorageService:
        """Lazy initialization of S3 storage."""
        if self._s3_storage is None:
            self._s3_storage = S3StorageService()
        return self._s3_storage
    
    @performance_monitor.time_operation("aws_idp_process_document")
    def process_document(
        self, 
        document_path: str, 
        options: Optional[IDPProcessingOptions] = None
    ) -> IDPResult:
        """
        Process document using AWS IDP pipeline.
        This is the main method that implements the AWS IDP workflow.
        
        Args:
            document_path: Path to the document file.
            options: Processing options.
            
        Returns:
            IDPResult with processing results.
        """
        start_time = time.time()
        options = options or IDPProcessingOptions()
        
        logger.info(f"Starting AWS IDP processing for document: {document_path}")
        
        # Initialize result
        result = IDPResult(
            document_info={
                'filename': os.path.basename(document_path),
                'file_path': document_path,
                'file_size': os.path.getsize(document_path) if os.path.exists(document_path) else 0,
                'processing_timestamp': datetime.now().isoformat()
            }
        )
        
        try:
            # Step 1: Upload to S3 if enabled
            s3_key = None
            if options.use_s3_storage and self.s3_available:
                s3_result = self._upload_to_s3(document_path)
                result.s3_data = s3_result
                if s3_result.get('success'):
                    s3_key = s3_result.get('key')
                else:
                    result.errors.append(f"S3 upload failed: {s3_result.get('error')}")
            
            # Step 2: Extract text with Textract (OCR)
            extracted_text = ""
            if options.use_textract and self.textract_available:
                textract_result = self._process_with_textract(document_path, options)
                result.textract_data = textract_result
                extracted_text = textract_result.get('text', '')
                if not extracted_text:
                    result.errors.append("Textract failed to extract text")
            else:
                # Fallback to local processors if Textract not available
                extracted_text = self._fallback_text_extraction(document_path)
                if not extracted_text:
                    result.errors.append("Text extraction failed")
            
            # Step 3: Enrich with Bedrock (LLM analysis)
            if options.use_bedrock and self.bedrock_available and extracted_text:
                bedrock_result = self._process_with_bedrock(extracted_text, options)
                result.bedrock_data = bedrock_result
                if bedrock_result.get('errors'):
                    result.errors.extend(bedrock_result['errors'])
            
            # Step 4: Analyze with Comprehend (NLP)
            if options.use_comprehend and self.comprehend_available and extracted_text:
                comprehend_result = self._process_with_comprehend(extracted_text, options)
                result.comprehend_data = comprehend_result
                if comprehend_result.get('errors'):
                    result.errors.extend(comprehend_result['errors'])
            
            # Step 5: Cleanup if requested
            if options.cleanup_temp_files and s3_key:
                self._cleanup_temp_files(s3_key)
            
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            result.metadata = {
                'total_processing_time': processing_time,
                'services_used': self._get_services_used(options),
                'text_length': len(extracted_text),
                'has_errors': len(result.errors) > 0
            }
            
            logger.info(f"AWS IDP processing completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"AWS IDP processing failed: {str(e)}"
            logger.error(error_msg)
            
            result.processing_time = processing_time
            result.errors.append(error_msg)
            result.metadata = {
                'total_processing_time': processing_time,
                'failed': True,
                'error': str(e)
            }
            
            return result
    
    def _upload_to_s3(self, document_path: str) -> Dict[str, Any]:
        """Upload document to S3."""
        try:
            logger.info("Uploading document to S3")
            
            # Generate unique key
            filename = os.path.basename(document_path)
            timestamp = int(time.time())
            file_hash = hashlib.md5(filename.encode()).hexdigest()[:8]
            s3_key = f"idp-documents/{timestamp}-{file_hash}-{filename}"
            
            # Upload with metadata
            metadata = {
                'original-filename': filename,
                'upload-timestamp': datetime.now().isoformat(),
                'processing-type': 'aws-idp'
            }
            
            upload_result = self.s3_storage.upload_file(
                document_path, 
                key=s3_key, 
                metadata=metadata
            )
            
            if upload_result.success:
                return {
                    'success': True,
                    'bucket': upload_result.bucket,
                    'key': upload_result.key,
                    'size': upload_result.size,
                    'url': upload_result.url,
                    'upload_time': upload_result.upload_time
                }
            else:
                return {
                    'success': False,
                    'error': upload_result.error
                }
                
        except Exception as e:
            logger.error(f"S3 upload failed: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _process_with_textract(
        self, 
        document_path: str, 
        options: IDPProcessingOptions
    ) -> Dict[str, Any]:
        """Process document with AWS Textract."""
        try:
            logger.info("Processing document with Textract")
            
            # Extract text
            extracted_text = self.textract_processor.extract_text(document_path)
            
            # Extract metadata
            metadata = self.textract_processor.extract_metadata(document_path)
            
            textract_result = {
                'text': extracted_text,
                'metadata': metadata,
                'text_length': len(extracted_text),
                'extraction_method': 'aws_textract'
            }
            
            # Extract additional features if requested
            if options.textract_features:
                if 'TABLES' in options.textract_features:
                    tables = self.textract_processor.extract_tables(document_path)
                    textract_result['tables'] = tables
                
                if 'FORMS' in options.textract_features:
                    forms = self.textract_processor.extract_forms(document_path)
                    textract_result['forms'] = forms
            
            logger.info(f"Textract processing completed. Extracted {len(extracted_text)} characters")
            return textract_result
            
        except Exception as e:
            logger.error(f"Textract processing failed: {str(e)}")
            return {
                'text': '',
                'error': str(e),
                'extraction_method': 'aws_textract_failed'
            }
    
    def _process_with_bedrock(
        self, 
        text: str, 
        options: IDPProcessingOptions
    ) -> Dict[str, Any]:
        """Process text with Amazon Bedrock."""
        try:
            logger.info("Processing text with Bedrock")
            
            bedrock_result = {
                'model_id': options.bedrock_model_id or settings.AWS_BEDROCK_MODEL_ID,
                'processing_timestamp': datetime.now().isoformat(),
                'errors': []
            }
            
            # Generate summary if requested
            if options.generate_summary:
                try:
                    summary = self.bedrock_manager.summarize_document(text)
                    bedrock_result['summary'] = {
                        'text': summary,
                        'word_count': len(summary.split()),
                        'type': 'standard'
                    }
                    logger.info("Bedrock summary generation completed")
                except Exception as e:
                    error_msg = f"Summary generation failed: {str(e)}"
                    bedrock_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            # Extract entities if requested
            if options.extract_entities:
                try:
                    entities_raw = self.bedrock_manager.extract_entities(text)
                    # Try to parse JSON response
                    try:
                        entities = json.loads(entities_raw)
                    except json.JSONDecodeError:
                        entities = {'raw_response': entities_raw}
                    
                    bedrock_result['entities'] = entities
                    logger.info("Bedrock entity extraction completed")
                except Exception as e:
                    error_msg = f"Entity extraction failed: {str(e)}"
                    bedrock_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            # Answer questions if provided
            if options.answer_questions:
                bedrock_result['qa_results'] = []
                for question in options.answer_questions:
                    try:
                        answer = self.bedrock_manager.answer_question(text, question)
                        bedrock_result['qa_results'].append({
                            'question': question,
                            'answer': answer
                        })
                        logger.info(f"Bedrock Q&A completed for question: {question[:50]}...")
                    except Exception as e:
                        error_msg = f"Q&A failed for question '{question}': {str(e)}"
                        bedrock_result['errors'].append(error_msg)
                        logger.error(error_msg)
            
            return bedrock_result
            
        except Exception as e:
            logger.error(f"Bedrock processing failed: {str(e)}")
            return {
                'error': str(e),
                'errors': [str(e)]
            }
    
    def _process_with_comprehend(
        self, 
        text: str, 
        options: IDPProcessingOptions
    ) -> Dict[str, Any]:
        """Process text with Amazon Comprehend."""
        try:
            logger.info("Processing text with Comprehend")
            
            comprehend_result = {
                'processing_timestamp': datetime.now().isoformat(),
                'errors': []
            }
            
            # Detect language first
            language_code = 'en'  # Default
            if options.detect_language:
                try:
                    lang_result = self.comprehend_service.detect_language(text)
                    comprehend_result['language'] = lang_result.data
                    language_code = lang_result.language_code
                    logger.info(f"Comprehend language detection completed: {language_code}")
                except Exception as e:
                    error_msg = f"Language detection failed: {str(e)}"
                    comprehend_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            # Analyze sentiment
            if options.analyze_sentiment:
                try:
                    sentiment_result = self.comprehend_service.detect_sentiment(text, language_code)
                    comprehend_result['sentiment'] = sentiment_result.data
                    logger.info("Comprehend sentiment analysis completed")
                except Exception as e:
                    error_msg = f"Sentiment analysis failed: {str(e)}"
                    comprehend_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            # Detect entities
            if options.detect_entities:
                try:
                    entities_result = self.comprehend_service.detect_entities(text, language_code)
                    comprehend_result['entities'] = entities_result.data
                    logger.info("Comprehend entity detection completed")
                except Exception as e:
                    error_msg = f"Entity detection failed: {str(e)}"
                    comprehend_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            # Detect key phrases
            if options.detect_key_phrases:
                try:
                    phrases_result = self.comprehend_service.detect_key_phrases(text, language_code)
                    comprehend_result['key_phrases'] = phrases_result.data
                    logger.info("Comprehend key phrase detection completed")
                except Exception as e:
                    error_msg = f"Key phrase detection failed: {str(e)}"
                    comprehend_result['errors'].append(error_msg)
                    logger.error(error_msg)
            
            return comprehend_result
            
        except Exception as e:
            logger.error(f"Comprehend processing failed: {str(e)}")
            return {
                'error': str(e),
                'errors': [str(e)]
            }
    
    def _fallback_text_extraction(self, document_path: str) -> str:
        """Fallback text extraction using local processors."""
        try:
            logger.info("Using fallback text extraction")
            
            # Import local processors
            from processors.pdf_processor import PDFProcessor
            from processors.docx_processor import DOCXProcessor
            from processors.txt_processor import TXTProcessor
            
            file_ext = os.path.splitext(document_path)[1].lower()
            
            if file_ext == '.pdf':
                processor = PDFProcessor()
            elif file_ext == '.docx':
                processor = DOCXProcessor()
            elif file_ext == '.txt':
                processor = TXTProcessor()
            else:
                raise Exception(f"Unsupported file type: {file_ext}")
            
            return processor.extract_text(document_path)
            
        except Exception as e:
            logger.error(f"Fallback text extraction failed: {str(e)}")
            return ""
    
    def _cleanup_temp_files(self, s3_key: str):
        """Clean up temporary files."""
        try:
            if s3_key:
                self.s3_storage.delete_file(s3_key)
                logger.info(f"Cleaned up temporary S3 file: {s3_key}")
        except Exception as e:
            logger.warning(f"Cleanup failed: {str(e)}")
    
    def _get_services_used(self, options: IDPProcessingOptions) -> List[str]:
        """Get list of services used in processing."""
        services = []
        
        if options.use_textract and self.textract_available:
            services.append('textract')
        if options.use_bedrock and self.bedrock_available:
            services.append('bedrock')
        if options.use_comprehend and self.comprehend_available:
            services.append('comprehend')
        if options.use_s3_storage and self.s3_available:
            services.append('s3')
        
        return services
    
    def create_basic_pipeline(self, document_path: str) -> IDPResult:
        """
        Create a basic AWS IDP pipeline similar to the user's example.
        This implements the exact pattern shown in the user's code.
        """
        logger.info(f"Starting basic AWS IDP pipeline for: {document_path}")
        
        # Basic options
        options = IDPProcessingOptions(
            use_textract=True,
            use_bedrock=True,
            use_comprehend=True,
            generate_summary=True,
            extract_entities=True,
            analyze_sentiment=True
        )
        
        return self.process_document(document_path, options)
    
    def process_document_from_s3(
        self, 
        bucket: str, 
        key: str, 
        options: Optional[IDPProcessingOptions] = None
    ) -> IDPResult:
        """
        Process document directly from S3.
        
        Args:
            bucket: S3 bucket name.
            key: S3 object key.
            options: Processing options.
            
        Returns:
            IDPResult with processing results.
        """
        try:
            logger.info(f"Processing document from S3: s3://{bucket}/{key}")
            
            # Download file to temporary location
            temp_filename = f"/tmp/idp-{int(time.time())}-{os.path.basename(key)}"
            
            # Use configured S3 service with different bucket
            temp_s3_service = S3StorageService(bucket)
            success = temp_s3_service.download_file(key, temp_filename)
            
            if not success:
                raise Exception(f"Failed to download file from S3: s3://{bucket}/{key}")
            
            # Process the downloaded file
            result = self.process_document(temp_filename, options)
            
            # Update result with S3 info
            result.s3_data = {
                'source_bucket': bucket,
                'source_key': key,
                'downloaded_to': temp_filename
            }
            
            # Cleanup temp file
            try:
                os.remove(temp_filename)
                logger.info(f"Cleaned up temporary file: {temp_filename}")
            except Exception as e:
                logger.warning(f"Failed to cleanup temp file: {str(e)}")
            
            return result
            
        except Exception as e:
            error_msg = f"S3 document processing failed: {str(e)}"
            logger.error(error_msg)
            
            return IDPResult(
                document_info={
                    'source': f's3://{bucket}/{key}',
                    'processing_timestamp': datetime.now().isoformat()
                },
                errors=[error_msg],
                metadata={'failed': True, 'error': str(e)}
            )
    
    def test_all_services(self) -> Dict[str, bool]:
        """
        Test all AWS services connectivity.
        
        Returns:
            Dictionary with service test results.
        """
        logger.info("Testing all AWS services connectivity")
        
        results = {}
        
        # Test Textract
        if self.textract_available:
            try:
                results['textract'] = self.textract_processor.test_connection()
            except Exception as e:
                logger.error(f"Textract test failed: {str(e)}")
                results['textract'] = False
        else:
            results['textract'] = False
        
        # Test Bedrock
        if self.bedrock_available:
            try:
                results['bedrock'] = self.bedrock_manager.test_connection()
            except Exception as e:
                logger.error(f"Bedrock test failed: {str(e)}")
                results['bedrock'] = False
        else:
            results['bedrock'] = False
        
        # Test Comprehend
        if self.comprehend_available:
            try:
                results['comprehend'] = self.comprehend_service.test_connection()
            except Exception as e:
                logger.error(f"Comprehend test failed: {str(e)}")
                results['comprehend'] = False
        else:
            results['comprehend'] = False
        
        # Test S3
        if self.s3_available:
            try:
                results['s3'] = self.s3_storage.test_connection()
            except Exception as e:
                logger.error(f"S3 test failed: {str(e)}")
                results['s3'] = False
        else:
            results['s3'] = False
        
        # Overall status
        results['overall'] = all(results.values())
        
        logger.info(f"Service test results: {results}")
        return results
    
    def get_service_status(self) -> Dict[str, Any]:
        """
        Get comprehensive service status.
        
        Returns:
            Dictionary with service status information.
        """
        status = {
            'service_name': 'AWS Intelligent Document Processing',
            'timestamp': datetime.now().isoformat(),
            'configuration': {
                'textract_enabled': self.textract_available,
                'bedrock_enabled': self.bedrock_available,
                'comprehend_enabled': self.comprehend_available,
                's3_enabled': self.s3_available,
                'region': settings.AWS_REGION,
                's3_bucket': settings.AWS_S3_BUCKET,
                'bedrock_model': settings.AWS_BEDROCK_MODEL_ID
            },
            'service_tests': self.test_all_services(),
            'features': {
                'ocr_processing': self.textract_available,
                'llm_analysis': self.bedrock_available,
                'nlp_analysis': self.comprehend_available,
                'cloud_storage': self.s3_available,
                'complete_pipeline': all([
                    self.textract_available,
                    self.bedrock_available,
                    self.comprehend_available
                ])
            }
        }
        
        return status
    
    def cleanup(self):
        """Clean up all service resources."""
        try:
            if self._textract_processor:
                # Textract processor doesn't have cleanup method
                pass
            
            if self._bedrock_manager:
                self._bedrock_manager.cleanup()
            
            if self._comprehend_service:
                self._comprehend_service.cleanup()
            
            if self._s3_storage:
                self._s3_storage.cleanup()
            
            logger.info("AWS IDP Service cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during AWS IDP Service cleanup: {str(e)}")


# Global AWS IDP service instance
aws_idp_service = AWSIntelligentDocumentProcessing()


# Convenience function that matches the user's example
def process_document(document_path: str) -> Dict[str, Any]:
    """
    Process document using AWS IDP - matches the user's example pattern.
    
    Args:
        document_path: Path to document or S3 URI.
        
    Returns:
        Dictionary with processing results.
    """
    try:
        if document_path.startswith('s3://'):
            # Parse S3 URI
            parts = document_path.replace('s3://', '').split('/', 1)
            bucket = parts[0]
            key = parts[1] if len(parts) > 1 else ''
            
            result = aws_idp_service.process_document_from_s3(bucket, key)
        else:
            result = aws_idp_service.create_basic_pipeline(document_path)
        
        # Convert to dictionary format similar to user's example
        return {
            'textract_data': result.textract_data,
            'bedrock_data': result.bedrock_data,
            'comprehend_data': result.comprehend_data,
            's3_data': result.s3_data,
            'processing_time': result.processing_time,
            'errors': result.errors,
            'metadata': result.metadata
        }
        
    except Exception as e:
        logger.error(f"Document processing failed: {str(e)}")
        return {
            'error': str(e),
            'processing_time': 0,
            'errors': [str(e)]
        }