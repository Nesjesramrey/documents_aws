"""
Unit tests for AWS AI service module.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import time

from services.ai_service import (
    AWSAIService,
    SummaryOptions, 
    SummaryResult,
    QAOptions,
    QAResult,
    ExtractionOptions,
    ExtractionResult,
    ai_service
)
from models.document_models import ProcessedDocument


@pytest.fixture
def sample_document():
    """Create a sample ProcessedDocument for testing."""
    return ProcessedDocument(
        filename="test.pdf",
        file_type=".pdf",
        content="This is a test document with some sample content for testing purposes.",
        metadata={"test": "metadata"},
        word_count=15,
        page_count=1,
        upload_timestamp=datetime.now(),
        processing_status="completed"
    )


@pytest.fixture
def aws_ai_service():
    """Create an AWSAIService instance for testing."""
    return AWSAIService()


class TestSummaryOptions:
    """Test SummaryOptions dataclass."""
    
    def test_summary_options_default(self):
        """Test SummaryOptions with default values."""
        options = SummaryOptions()
        
        assert options.summary_type == "standard"
        assert options.max_length == 500
        assert options.model_id is None
        assert options.include_metadata is True
    
    def test_summary_options_custom(self):
        """Test SummaryOptions with custom values."""
        options = SummaryOptions(
            summary_type="executive",
            max_length=300,
            model_id="custom-model",
            include_metadata=False
        )
        
        assert options.summary_type == "executive"
        assert options.max_length == 300
        assert options.model_id == "custom-model"
        assert options.include_metadata is False


class TestSummaryResult:
    """Test SummaryResult dataclass."""
    
    def test_summary_result_creation(self):
        """Test SummaryResult creation."""
        result = SummaryResult(
            summary="Test summary",
            summary_type="standard",
            word_count=10,
            processing_time=1.5,
            model_used="claude-3",
            metadata={"test": "data"}
        )
        
        assert result.summary == "Test summary"
        assert result.summary_type == "standard"
        assert result.word_count == 10
        assert result.processing_time == 1.5
        assert result.model_used == "claude-3"
        assert result.metadata == {"test": "data"}


class TestQAOptions:
    """Test QAOptions dataclass."""
    
    def test_qa_options_default(self):
        """Test QAOptions with default values."""
        options = QAOptions()
        
        assert options.qa_type == "standard"
        assert options.include_context is True
        assert options.max_context_length == 2000
        assert options.model_id is None
        assert options.confidence_threshold == 0.5
    
    def test_qa_options_custom(self):
        """Test QAOptions with custom values."""
        options = QAOptions(
            qa_type="confidence",
            include_context=False,
            max_context_length=1000,
            model_id="custom-model",
            confidence_threshold=0.8
        )
        
        assert options.qa_type == "confidence"
        assert options.include_context is False
        assert options.max_context_length == 1000
        assert options.model_id == "custom-model"
        assert options.confidence_threshold == 0.8


class TestQAResult:
    """Test QAResult dataclass."""
    
    def test_qa_result_creation(self):
        """Test QAResult creation."""
        result = QAResult(
            question="What is this?",
            answer="This is a test",
            confidence=0.9,
            context_used="Sample context",
            processing_time=2.0,
            model_used="claude-3",
            metadata={"test": "data"}
        )
        
        assert result.question == "What is this?"
        assert result.answer == "This is a test"
        assert result.confidence == 0.9
        assert result.context_used == "Sample context"
        assert result.processing_time == 2.0
        assert result.model_used == "claude-3"
        assert result.metadata == {"test": "data"}


class TestExtractionOptions:
    """Test ExtractionOptions dataclass."""
    
    def test_extraction_options_default(self):
        """Test ExtractionOptions with default values."""
        options = ExtractionOptions()
        
        assert options.extraction_type == "entities"
        assert options.output_format == "json"
        assert options.use_comprehend is True
        assert options.use_bedrock is True
        assert options.include_confidence is True
        assert options.min_confidence == 0.5
    
    def test_extraction_options_custom(self):
        """Test ExtractionOptions with custom values."""
        options = ExtractionOptions(
            extraction_type="financial",
            output_format="csv",
            use_comprehend=False,
            use_bedrock=True,
            include_confidence=False,
            min_confidence=0.8
        )
        
        assert options.extraction_type == "financial"
        assert options.output_format == "csv"
        assert options.use_comprehend is False
        assert options.use_bedrock is True
        assert options.include_confidence is False
        assert options.min_confidence == 0.8


class TestExtractionResult:
    """Test ExtractionResult dataclass."""
    
    def test_extraction_result_creation(self):
        """Test ExtractionResult creation."""
        result = ExtractionResult(
            extraction_type="entities",
            extracted_data={"entities": []},
            output_format="json",
            processing_time=1.0,
            services_used=["bedrock", "comprehend"],
            confidence=0.9,
            metadata={"test": "data"}
        )
        
        assert result.extraction_type == "entities"
        assert result.extracted_data == {"entities": []}
        assert result.output_format == "json"
        assert result.processing_time == 1.0
        assert result.services_used == ["bedrock", "comprehend"]
        assert result.confidence == 0.9
        assert result.metadata == {"test": "data"}


class TestAWSAIService:
    """Test AWSAIService class."""
    
    def test_initialization(self):
        """Test AWSAIService initialization."""
        service = AWSAIService()
        
        assert service.aws_idp is not None
        assert service.bedrock_manager is not None
        assert service.comprehend_service is not None
        assert service.error_handler is not None
        assert service.executor is not None
    
    @patch('services.ai_service.BedrockManager')
    def test_generate_summary_success(self, mock_bedrock_manager, aws_ai_service, sample_document):
        """Test successful summary generation."""
        # Mock the bedrock manager
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Test summary content"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test summary generation
        options = SummaryOptions(summary_type="standard", max_length=200)
        result = aws_ai_service.generate_summary(sample_document, options)
        
        # Assertions
        assert isinstance(result, SummaryResult)
        assert result.summary == "Test summary content"
        assert result.summary_type == "standard"
        assert result.word_count == 3  # "Test summary content" = 3 words
        assert result.processing_time > 0
        assert "aws_bedrock" in result.model_used
        
        # Verify bedrock was called correctly
        mock_bedrock_instance.summarize_document.assert_called_once_with(
            sample_document.content,
            summary_type="standard",
            max_length=200
        )
    
    @patch('services.ai_service.BedrockManager')
    def test_generate_summary_error(self, mock_bedrock_manager, aws_ai_service, sample_document):
        """Test summary generation with error."""
        # Mock the bedrock manager to raise an exception
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.side_effect = Exception("Test error")
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test summary generation
        result = aws_ai_service.generate_summary(sample_document)
        
        # Assertions
        assert isinstance(result, SummaryResult)
        assert "Error generating summary" in result.summary
        assert result.word_count == 0
        assert "error" in result.metadata
    
    def test_generate_summary_empty_content(self, aws_ai_service):
        """Test summary generation with minimal document content."""
        # ProcessedDocument doesn't allow truly empty content, so use minimal content
        minimal_document = ProcessedDocument(
            filename="minimal.pdf",
            file_type=".pdf",
            content=" ",  # Single space to pass validation
            metadata={},
            word_count=0,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
        
        result = aws_ai_service.generate_summary(minimal_document)
        
        assert isinstance(result, SummaryResult)
        # With minimal content, the service should handle it gracefully
        assert result.processing_time >= 0
    
    @patch('services.ai_service.BedrockManager')
    def test_answer_question_success(self, mock_bedrock_manager, aws_ai_service, sample_document):
        """Test successful question answering."""
        # Mock the bedrock manager
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.answer_question.return_value = "This is the answer"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test question answering
        question = "What is this document about?"
        options = QAOptions(qa_type="standard")
        result = aws_ai_service.answer_question(sample_document, question, options)
        
        # Assertions
        assert isinstance(result, QAResult)
        assert result.question == question
        assert result.answer == "This is the answer"
        assert result.processing_time > 0
        assert "aws_bedrock" in result.model_used
        
        # Verify bedrock was called correctly
        mock_bedrock_instance.answer_question.assert_called_once()
    
    @patch('services.ai_service.BedrockManager')
    def test_answer_question_error(self, mock_bedrock_manager, aws_ai_service, sample_document):
        """Test question answering with error."""
        # Mock the bedrock manager to raise an exception
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.answer_question.side_effect = Exception("Test error")
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test question answering
        result = aws_ai_service.answer_question(sample_document, "Test question?")
        
        # Assertions
        assert isinstance(result, QAResult)
        assert "Error answering question" in result.answer
        assert "error" in result.metadata
    
    def test_answer_question_empty_question(self, aws_ai_service, sample_document):
        """Test question answering with empty question."""
        result = aws_ai_service.answer_question(sample_document, "")
        
        assert isinstance(result, QAResult)
        assert "Error answering question" in result.answer
        assert "Question cannot be empty" in result.answer
    
    @patch('services.ai_service.ComprehendService')
    @patch('services.ai_service.BedrockManager')
    def test_extract_data_success(self, mock_bedrock_manager, mock_comprehend_service, aws_ai_service, sample_document):
        """Test successful data extraction."""
        # Mock services
        mock_comprehend_instance = Mock()
        mock_comprehend_result = Mock()
        mock_comprehend_result.data = {"entities": ["test"]}
        mock_comprehend_instance.detect_entities.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_sentiment.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_key_phrases.return_value = mock_comprehend_result
        aws_ai_service.comprehend_service = mock_comprehend_instance
        
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.extract_entities.return_value = '{"people": ["John"], "organizations": []}'
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test data extraction
        options = ExtractionOptions(extraction_type="entities")
        result = aws_ai_service.extract_data(sample_document, options)
        
        # Assertions
        assert isinstance(result, ExtractionResult)
        assert result.extraction_type == "entities"
        assert len(result.services_used) > 0
        assert result.processing_time > 0
        assert "comprehend" in result.services_used or "bedrock" in result.services_used
    
    @patch('services.ai_service.ComprehendService')
    @patch('services.ai_service.BedrockManager')
    def test_extract_data_error(self, mock_bedrock_manager, mock_comprehend_service, aws_ai_service, sample_document):
        """Test data extraction with error."""
        # Mock services to raise exceptions
        mock_comprehend_instance = Mock()
        mock_comprehend_instance.detect_entities.side_effect = Exception("Comprehend error")
        aws_ai_service.comprehend_service = mock_comprehend_instance
        
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.extract_entities.side_effect = Exception("Bedrock error")
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test data extraction
        result = aws_ai_service.extract_data(sample_document)
        
        # Assertions
        assert isinstance(result, ExtractionResult)
        # Even with errors, it should return a result with empty services_used
        assert len(result.services_used) == 0
    
    def test_extract_data_empty_content(self, aws_ai_service):
        """Test data extraction with minimal document content."""
        # ProcessedDocument doesn't allow truly empty content, so use minimal content
        minimal_document = ProcessedDocument(
            filename="minimal.pdf",
            file_type=".pdf",
            content=" ",  # Single space to pass validation
            metadata={},
            word_count=0,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
        
        result = aws_ai_service.extract_data(minimal_document)
        
        assert isinstance(result, ExtractionResult)
        # With minimal content, the service should handle it gracefully
        assert result.processing_time >= 0
    
    @patch('services.ai_service.AWSIntelligentDocumentProcessing')
    def test_get_service_status(self, mock_aws_idp, aws_ai_service):
        """Test getting service status."""
        # Mock AWS IDP service
        mock_idp_instance = Mock()
        mock_idp_instance.test_all_services.return_value = {
            'overall': True,
            'textract': True,
            'bedrock': True,
            'comprehend': True,
            's3': False
        }
        aws_ai_service.aws_idp = mock_idp_instance
        
        # Test service status
        status = aws_ai_service.get_service_status()
        
        # Assertions
        assert isinstance(status, dict)
        assert status["service_name"] == "AWS AI Service"
        assert status["available"] is True
        assert "services" in status
        assert "configuration" in status
        assert "features" in status
        
        # Check specific services
        assert status["services"]["textract"] is True
        assert status["services"]["bedrock"] is True
        assert status["services"]["comprehend"] is True
        assert status["services"]["s3"] is False
    
    @patch('services.ai_service.AWSIntelligentDocumentProcessing')
    def test_get_service_status_error(self, mock_aws_idp, aws_ai_service):
        """Test getting service status with error."""
        # Mock AWS IDP service to raise exception
        mock_idp_instance = Mock()
        mock_idp_instance.test_all_services.side_effect = Exception("Service error")
        aws_ai_service.aws_idp = mock_idp_instance
        
        # Test service status
        status = aws_ai_service.get_service_status()
        
        # Assertions
        assert isinstance(status, dict)
        assert status["available"] is False
        assert "error" in status
    
    @patch('services.ai_service.AWSIntelligentDocumentProcessing')
    def test_test_connection_success(self, mock_aws_idp, aws_ai_service):
        """Test successful connection test."""
        # Mock AWS IDP service
        mock_idp_instance = Mock()
        mock_idp_instance.test_all_services.return_value = {'overall': True}
        aws_ai_service.aws_idp = mock_idp_instance
        
        # Test connection
        result = aws_ai_service.test_connection()
        
        # Assertions
        assert result is True
    
    @patch('services.ai_service.AWSIntelligentDocumentProcessing')
    def test_test_connection_failure(self, mock_aws_idp, aws_ai_service):
        """Test failed connection test."""
        # Mock AWS IDP service
        mock_idp_instance = Mock()
        mock_idp_instance.test_all_services.return_value = {'overall': False}
        aws_ai_service.aws_idp = mock_idp_instance
        
        # Test connection
        result = aws_ai_service.test_connection()
        
        # Assertions
        assert result is False
    
    @patch('services.ai_service.AWSIntelligentDocumentProcessing')
    def test_test_connection_error(self, mock_aws_idp, aws_ai_service):
        """Test connection test with error."""
        # Mock AWS IDP service to raise exception
        mock_idp_instance = Mock()
        mock_idp_instance.test_all_services.side_effect = Exception("Connection error")
        aws_ai_service.aws_idp = mock_idp_instance
        
        # Test connection
        result = aws_ai_service.test_connection()
        
        # Assertions
        assert result is False
    
    def test_cleanup(self, aws_ai_service):
        """Test service cleanup."""
        # Mock the services
        aws_ai_service.bedrock_manager = Mock()
        aws_ai_service.comprehend_service = Mock()
        aws_ai_service.aws_idp = Mock()
        aws_ai_service.executor = Mock()
        
        # Test cleanup
        aws_ai_service.cleanup()
        
        # Verify cleanup was called on all services
        aws_ai_service.bedrock_manager.cleanup.assert_called_once()
        aws_ai_service.comprehend_service.cleanup.assert_called_once()
        aws_ai_service.aws_idp.cleanup.assert_called_once()
        aws_ai_service.executor.shutdown.assert_called_once_with(wait=True)


class TestGlobalAIService:
    """Test global AI service instance."""
    
    def test_global_ai_service_exists(self):
        """Test that global ai_service instance exists."""
        assert ai_service is not None
        assert isinstance(ai_service, AWSAIService)
    
    def test_backward_compatibility_aliases(self):
        """Test backward compatibility aliases."""
        from services.ai_service import AIService
        assert AIService == AWSAIService


# Integration-style tests (these would typically be in integration tests)
class TestAWSAIServiceIntegration:
    """Integration-style tests for AWS AI Service."""
    
    @pytest.mark.skipif(True, reason="Integration tests require --run-integration flag")
    def test_real_aws_service_status(self):
        """Test real AWS service status (requires AWS credentials)."""
        service = AWSAIService()
        status = service.get_service_status()
        
        assert isinstance(status, dict)
        assert "service_name" in status
        assert "available" in status
        assert "services" in status
    
    @pytest.mark.skipif(True, reason="Integration tests require --run-integration flag")
    def test_real_aws_connection(self):
        """Test real AWS connection (requires AWS credentials)."""
        service = AWSAIService()
        result = service.test_connection()
        
        assert isinstance(result, bool)
        # Note: result may be False if AWS credentials are not configured