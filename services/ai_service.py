"""
AWS-only AI service for document processing operations including summarization, QA, and extraction.
This service uses only AWS services: Textract, Bedrock, Comprehend, and S3.
"""
import logging
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import asyncio
from concurrent.futures import ThreadPoolExecutor

from services.aws_idp_service import AWSIntelligentDocumentProcessing, IDPProcessingOptions, IDPResult
from ai.bedrock_integration import BedrockManager
from services.aws_comprehend_service import ComprehendService
from models.document_models import ProcessedDocument, AIResult
from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger
from utils.performance_monitor import performance_monitor
from utils.session_optimizer import session_optimizer


logger = get_logger(__name__)


@dataclass
class SummaryOptions:
    """Options for document summarization using AWS Bedrock."""
    summary_type: str = "standard"  # standard, executive, bullet
    max_length: int = 500
    model_id: Optional[str] = None
    include_metadata: bool = True


@dataclass
class SummaryResult:
    """Result of AWS Bedrock document summarization."""
    summary: str
    summary_type: str
    word_count: int
    processing_time: float
    model_used: str
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = None


@dataclass
class QAOptions:
    """Options for question answering using AWS Bedrock."""
    qa_type: str = "standard"  # standard, confidence, conversational
    include_context: bool = True
    max_context_length: int = 2000
    model_id: Optional[str] = None
    confidence_threshold: float = 0.5


@dataclass
class QAResult:
    """Result of AWS Bedrock question answering."""
    question: str
    answer: str
    confidence: Optional[float] = None
    context_used: Optional[str] = None
    processing_time: float = 0.0
    model_used: str = ""
    metadata: Dict[str, Any] = None


@dataclass
class ExtractionOptions:
    """Options for data extraction using AWS services."""
    extraction_type: str = "entities"  # entities, structured, financial
    output_format: str = "json"  # json, csv
    use_comprehend: bool = True  # Use Comprehend for NLP
    use_bedrock: bool = True  # Use Bedrock for LLM extraction
    include_confidence: bool = True
    min_confidence: float = 0.5


@dataclass
class ExtractionResult:
    """Result of AWS data extraction."""
    extraction_type: str
    extracted_data: Dict[str, Any]
    output_format: str
    processing_time: float
    services_used: List[str]
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = None


class AWSAIService:
    """
    AWS-only AI service that provides document processing capabilities using AWS services.
    This replaces the old OpenAI/LangChain based service.
    """
    
    def __init__(self):
        """Initialize AWS AI service."""
        self.aws_idp = AWSIntelligentDocumentProcessing()
        self.bedrock_manager = BedrockManager()
        self.comprehend_service = ComprehendService()
        self.error_handler = ErrorHandler()
        self.executor = ThreadPoolExecutor(max_workers=settings.MAX_CONCURRENT_REQUESTS)
        
        logger.info("AWS AI Service initialized")
    
    @performance_monitor.time_operation("aws_ai_summarization")
    def generate_summary(
        self, 
        document: ProcessedDocument, 
        options: Optional[SummaryOptions] = None
    ) -> SummaryResult:
        """
        Generate document summary using AWS Bedrock.
        
        Args:
            document: Processed document to summarize.
            options: Summarization options.
            
        Returns:
            SummaryResult with generated summary.
        """
        start_time = time.time()
        options = options or SummaryOptions()
        
        try:
            logger.info(f"Starting AWS Bedrock summarization for document: {document.filename}")
            
            # Validate document content
            if not document.content or len(document.content.strip()) == 0:
                raise ValueError("Document content is empty")
            
            # Use Bedrock for summarization
            model_id = options.model_id or settings.AWS_BEDROCK_MODEL_ID
            
            summary = self.bedrock_manager.summarize_document(
                document.content,
                summary_type=options.summary_type,
                max_length=options.max_length
            )
            
            processing_time = time.time() - start_time
            
            result = SummaryResult(
                summary=summary,
                summary_type=options.summary_type,
                word_count=len(summary.split()),
                processing_time=processing_time,
                model_used=model_id,
                metadata={
                    "original_word_count": document.word_count,
                    "compression_ratio": len(summary.split()) / document.word_count if document.word_count > 0 else 0,
                    "document_type": document.file_type,
                    "service": "aws_bedrock"
                }
            )
            
            logger.info(f"AWS summarization completed successfully in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"AWS summarization failed: {str(e)}"
            logger.error(error_msg)
            
            return SummaryResult(
                summary=f"Error generating summary: {str(e)}",
                summary_type=options.summary_type,
                word_count=0,
                processing_time=processing_time,
                model_used=options.model_id or settings.AWS_BEDROCK_MODEL_ID,
                metadata={"error": str(e), "service": "aws_bedrock"}
            )
    
    @performance_monitor.time_operation("aws_ai_qa")
    def answer_question(
        self,
        document: ProcessedDocument,
        question: str,
        options: Optional[QAOptions] = None
    ) -> QAResult:
        """
        Answer question about document using AWS Bedrock.
        
        Args:
            document: Document to query.
            question: Question to answer.
            options: QA options.
            
        Returns:
            QAResult with answer and metadata.
        """
        start_time = time.time()
        options = options or QAOptions()
        
        try:
            logger.info(f"Starting AWS Bedrock Q&A for document: {document.filename}")
            
            # Validate inputs
            if not question or not question.strip():
                raise ValueError("Question cannot be empty")
            
            if not document.content or len(document.content.strip()) == 0:
                raise ValueError("Document content is empty")
            
            # Prepare context
            context = document.content
            if len(context) > options.max_context_length:
                context = context[:options.max_context_length]
                logger.warning(f"Context truncated to {options.max_context_length} characters")
            
            # Use Bedrock for Q&A
            model_id = options.model_id or settings.AWS_BEDROCK_MODEL_ID
            
            answer = self.bedrock_manager.answer_question(
                context,
                question,
                include_confidence=(options.qa_type == "confidence")
            )
            
            processing_time = time.time() - start_time
            
            result = QAResult(
                question=question,
                answer=answer,
                context_used=context[:200] + "..." if len(context) > 200 else context,
                processing_time=processing_time,
                model_used=model_id,
                metadata={
                    "qa_type": options.qa_type,
                    "context_length": len(context),
                    "document_type": document.file_type,
                    "service": "aws_bedrock"
                }
            )
            
            logger.info(f"AWS Q&A completed successfully in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"AWS Q&A failed: {str(e)}"
            logger.error(error_msg)
            
            return QAResult(
                question=question,
                answer=f"Error answering question: {str(e)}",
                processing_time=processing_time,
                model_used=options.model_id or settings.AWS_BEDROCK_MODEL_ID,
                metadata={"error": str(e), "service": "aws_bedrock"}
            )
    
    @performance_monitor.time_operation("aws_ai_extraction")
    def extract_data(
        self,
        document: ProcessedDocument,
        options: Optional[ExtractionOptions] = None
    ) -> ExtractionResult:
        """
        Extract structured data from document using AWS services.
        
        Args:
            document: Document to extract from.
            options: Extraction options.
            
        Returns:
            ExtractionResult with extracted data.
        """
        start_time = time.time()
        options = options or ExtractionOptions()
        
        try:
            logger.info(f"Starting AWS data extraction for document: {document.filename}")
            
            # Validate document content
            if not document.content or len(document.content.strip()) == 0:
                raise ValueError("Document content is empty")
            
            services_used = []
            extracted_data = {}
            
            # Use Comprehend for NLP-based extraction
            if options.use_comprehend:
                try:
                    if options.extraction_type == "entities":
                        comprehend_result = self.comprehend_service.detect_entities(document.content)
                        extracted_data["comprehend_entities"] = comprehend_result.data
                        services_used.append("comprehend")
                    
                    # Always get sentiment and key phrases for context
                    sentiment_result = self.comprehend_service.detect_sentiment(document.content)
                    key_phrases_result = self.comprehend_service.detect_key_phrases(document.content)
                    
                    extracted_data["sentiment"] = sentiment_result.data
                    extracted_data["key_phrases"] = key_phrases_result.data
                    
                except Exception as e:
                    logger.warning(f"Comprehend extraction failed: {str(e)}")
            
            # Use Bedrock for LLM-based extraction
            if options.use_bedrock:
                try:
                    if options.extraction_type == "entities":
                        bedrock_entities = self.bedrock_manager.extract_entities(document.content)
                        extracted_data["bedrock_entities"] = bedrock_entities
                    elif options.extraction_type == "structured":
                        structured_data = self.bedrock_manager.extract_structured_data(document.content)
                        extracted_data["structured_data"] = structured_data
                    elif options.extraction_type == "financial":
                        financial_data = self.bedrock_manager.extract_financial_data(document.content)
                        extracted_data["financial_data"] = financial_data
                    
                    services_used.append("bedrock")
                    
                except Exception as e:
                    logger.warning(f"Bedrock extraction failed: {str(e)}")
            
            processing_time = time.time() - start_time
            
            result = ExtractionResult(
                extraction_type=options.extraction_type,
                extracted_data=extracted_data,
                output_format=options.output_format,
                processing_time=processing_time,
                services_used=services_used,
                metadata={
                    "document_type": document.file_type,
                    "content_length": len(document.content),
                    "services_used": services_used,
                    "extraction_method": "aws_services"
                }
            )
            
            logger.info(f"AWS data extraction completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"AWS data extraction failed: {str(e)}"
            logger.error(error_msg)
            
            return ExtractionResult(
                extraction_type=options.extraction_type,
                extracted_data={"error": str(e)},
                output_format=options.output_format,
                processing_time=processing_time,
                services_used=[],
                metadata={"error": str(e), "services_used": []}
            )
    
    def get_service_status(self) -> Dict[str, Any]:
        """
        Get status of AWS AI services.
        
        Returns:
            Status dictionary.
        """
        try:
            # Test AWS services
            aws_status = self.aws_idp.test_all_services()
            
            status = {
                "service_name": "AWS AI Service",
                "timestamp": time.time(),
                "available": aws_status.get('overall', False),
                "services": {
                    "textract": aws_status.get('textract', False),
                    "bedrock": aws_status.get('bedrock', False),
                    "comprehend": aws_status.get('comprehend', False),
                    "s3": aws_status.get('s3', False)
                },
                "configuration": {
                    "region": settings.AWS_REGION,
                    "s3_bucket": settings.AWS_S3_BUCKET,
                    "bedrock_model": settings.AWS_BEDROCK_MODEL_ID,
                    "textract_enabled": settings.USE_AWS_TEXTRACT,
                    "bedrock_enabled": settings.USE_AWS_BEDROCK,
                    "comprehend_enabled": settings.USE_AWS_COMPREHEND
                },
                "features": {
                    "summarization": aws_status.get('bedrock', False),
                    "question_answering": aws_status.get('bedrock', False),
                    "entity_extraction": aws_status.get('comprehend', False) or aws_status.get('bedrock', False),
                    "sentiment_analysis": aws_status.get('comprehend', False),
                    "ocr_processing": aws_status.get('textract', False),
                    "cloud_storage": aws_status.get('s3', False)
                }
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Service status check failed: {str(e)}")
            return {
                "service_name": "AWS AI Service",
                "timestamp": time.time(),
                "available": False,
                "error": str(e)
            }
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report."""
        return performance_monitor.get_performance_report()
    
    def test_connection(self) -> bool:
        """
        Test connection to AWS services.
        
        Returns:
            True if all services are accessible, False otherwise.
        """
        try:
            test_results = self.aws_idp.test_all_services()
            return test_results.get('overall', False)
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False
    
    def cleanup(self):
        """Clean up all service resources."""
        try:
            self.bedrock_manager.cleanup()
            self.comprehend_service.cleanup()
            self.aws_idp.cleanup()
            
            if self.executor:
                self.executor.shutdown(wait=True)
            
            logger.info("AWS AI Service cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during AWS AI Service cleanup: {str(e)}")


# Global AWS AI service instance (replaces the old ai_service)
ai_service = AWSAIService()


# Backward compatibility aliases for existing code
AIService = AWSAIService  # Allow existing code to use AIService