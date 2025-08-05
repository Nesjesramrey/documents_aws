"""
Integration tests for AWS AI service functionality.
"""
import pytest
import os
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.ai_service import (
    AWSAIService,
    SummaryOptions,
    QAOptions,
    ExtractionOptions,
    ai_service
)
from services.aws_idp_service import AWSIntelligentDocumentProcessing
from models.document_models import ProcessedDocument


@pytest.fixture
def sample_document():
    """Create a sample ProcessedDocument for integration testing."""
    return ProcessedDocument(
        filename="integration_test.pdf",
        file_type=".pdf",
        content="This is a comprehensive test document for AWS AI service integration testing. "
                "It contains multiple sentences and paragraphs to test various AI capabilities. "
                "The document discusses technology, business processes, and analytical methodologies.",
        metadata={"test": "integration", "source": "pytest"},
        word_count=30,
        page_count=1,
        upload_timestamp=datetime.now(),
        processing_status="completed"
    )


@pytest.fixture
def aws_ai_service():
    """Create an AWSAIService instance for integration testing."""
    return AWSAIService()


@pytest.fixture 
def aws_idp_service():
    """Create an AWS IDP service for integration testing."""
    return AWSIntelligentDocumentProcessing()


class TestAWSAIServiceIntegration:
    """Integration tests for AWS AI Service."""
    
    def test_service_initialization(self, aws_ai_service):
        """Test that AWS AI service initializes correctly."""
        assert aws_ai_service is not None
        assert hasattr(aws_ai_service, 'aws_idp')
        assert hasattr(aws_ai_service, 'bedrock_manager')
        assert hasattr(aws_ai_service, 'comprehend_service')
        assert hasattr(aws_ai_service, 'error_handler')
    
    def test_service_status_integration(self, aws_ai_service):
        """Test getting service status."""
        status = aws_ai_service.get_service_status()
        
        assert isinstance(status, dict)
        assert "service_name" in status
        assert "available" in status
        assert "services" in status
        assert "configuration" in status
        assert "features" in status
        
        # Check service components
        services = status["services"]
        assert "textract" in services
        assert "bedrock" in services
        assert "comprehend" in services
        assert "s3" in services
    
    def test_connection_test_integration(self, aws_ai_service):
        """Test connection testing functionality."""
        result = aws_ai_service.test_connection()
        assert isinstance(result, bool)
        # Note: Result depends on AWS credentials configuration
    
    @patch('services.ai_service.BedrockManager')
    def test_summarization_integration(self, mock_bedrock, aws_ai_service, sample_document):
        """Test document summarization integration."""
        # Mock Bedrock manager
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Integration test summary"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test summarization
        options = SummaryOptions(summary_type="standard", max_length=100)
        result = aws_ai_service.generate_summary(sample_document, options)
        
        assert result is not None
        assert hasattr(result, 'summary')
        assert hasattr(result, 'processing_time')
        assert hasattr(result, 'model_used')
        assert result.processing_time > 0
        
        # Verify Bedrock was called
        mock_bedrock_instance.summarize_document.assert_called_once()
    
    @patch('services.ai_service.BedrockManager')
    def test_qa_integration(self, mock_bedrock, aws_ai_service, sample_document):
        """Test question answering integration."""
        # Mock Bedrock manager
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.answer_question.return_value = "Integration test answer"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test Q&A
        question = "What is this document about?"
        options = QAOptions(qa_type="standard")
        result = aws_ai_service.answer_question(sample_document, question, options)
        
        assert result is not None
        assert hasattr(result, 'question')
        assert hasattr(result, 'answer')
        assert hasattr(result, 'processing_time')
        assert result.question == question
        assert result.processing_time > 0
        
        # Verify Bedrock was called
        mock_bedrock_instance.answer_question.assert_called_once()
    
    @patch('services.ai_service.ComprehendService')
    @patch('services.ai_service.BedrockManager')
    def test_extraction_integration(self, mock_bedrock, mock_comprehend, aws_ai_service, sample_document):
        """Test data extraction integration."""
        # Mock services
        mock_comprehend_instance = Mock()
        mock_comprehend_result = Mock()
        mock_comprehend_result.data = {"entities": ["test"], "sentiment": {"sentiment": "POSITIVE"}}
        mock_comprehend_instance.detect_entities.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_sentiment.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_key_phrases.return_value = mock_comprehend_result
        aws_ai_service.comprehend_service = mock_comprehend_instance
        
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.extract_entities.return_value = '{"people": ["Test Person"]}'
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test extraction
        options = ExtractionOptions(extraction_type="entities")
        result = aws_ai_service.extract_data(sample_document, options)
        
        assert result is not None
        assert hasattr(result, 'extracted_data')
        assert hasattr(result, 'services_used')
        assert hasattr(result, 'processing_time')
        assert len(result.services_used) > 0
        assert result.processing_time > 0
    
    def test_error_handling_integration(self, aws_ai_service):
        """Test error handling in integration scenarios."""
        # Test with empty document
        empty_doc = ProcessedDocument(
            filename="empty.pdf",
            file_type=".pdf",
            content="",
            metadata={},
            word_count=0,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
        
        # Should handle empty content gracefully
        summary_result = aws_ai_service.generate_summary(empty_doc)
        assert "Error generating summary" in summary_result.summary
        
        qa_result = aws_ai_service.answer_question(empty_doc, "Test question?")
        assert "Error answering question" in qa_result.answer
        
        extraction_result = aws_ai_service.extract_data(empty_doc)
        assert "error" in extraction_result.extracted_data


class TestAWSIDPServiceIntegration:
    """Integration tests for AWS IDP Service."""
    
    def test_idp_service_initialization(self, aws_idp_service):
        """Test that AWS IDP service initializes correctly."""
        assert aws_idp_service is not None
        assert hasattr(aws_idp_service, 'textract_available')
        assert hasattr(aws_idp_service, 'bedrock_available')
        assert hasattr(aws_idp_service, 'comprehend_available')
        assert hasattr(aws_idp_service, 's3_available')
    
    def test_service_status_integration(self, aws_idp_service):
        """Test getting AWS IDP service status."""
        status = aws_idp_service.get_service_status()
        
        assert isinstance(status, dict)
        assert "service_name" in status
        assert "configuration" in status
        assert "service_tests" in status
        assert "features" in status
    
    def test_service_testing_integration(self, aws_idp_service):
        """Test AWS service testing functionality."""
        test_results = aws_idp_service.test_all_services()
        
        assert isinstance(test_results, dict)
        assert "overall" in test_results
        assert "textract" in test_results
        assert "bedrock" in test_results
        assert "comprehend" in test_results
        assert "s3" in test_results
        
        # All values should be booleans
        for service, status in test_results.items():
            assert isinstance(status, bool)
    
    @pytest.mark.skipif(not os.path.exists("tests/fixtures/sample.pdf"), 
                       reason="Sample PDF not available")
    def test_document_processing_integration(self, aws_idp_service):
        """Test document processing with real file (if available)."""
        # This test would run if a sample file exists
        # It's marked to skip if the file doesn't exist
        pass


class TestServiceInteraction:
    """Test interaction between different services."""
    
    def test_ai_service_uses_idp_correctly(self, aws_ai_service):
        """Test that AI service correctly uses IDP service."""
        # Get status from AI service
        ai_status = aws_ai_service.get_service_status()
        
        # Get status from IDP service directly
        idp_status = aws_ai_service.aws_idp.get_service_status()
        
        # Both should provide service information
        assert "available" in ai_status
        assert "service_tests" in idp_status
        
        # AI service should reflect IDP service status
        assert ai_status["available"] == idp_status["service_tests"].get("overall", False)
    
    def test_service_cleanup_integration(self, aws_ai_service):
        """Test service cleanup functionality."""
        # Mock the underlying services to verify cleanup is called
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
        aws_ai_service.executor.shutdown.assert_called_once()


class TestPerformanceIntegration:
    """Test performance aspects of AWS integration."""
    
    def test_performance_monitoring(self, aws_ai_service):
        """Test that performance monitoring works."""
        report = aws_ai_service.get_performance_report()
        
        assert isinstance(report, dict)
        # Performance monitor should return some data structure
    
    @patch('services.ai_service.BedrockManager')
    def test_concurrent_operations(self, mock_bedrock, aws_ai_service, sample_document):
        """Test concurrent AI operations."""
        # Mock Bedrock manager
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Concurrent test summary"
        mock_bedrock_instance.answer_question.return_value = "Concurrent test answer"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test multiple operations
        summary_result = aws_ai_service.generate_summary(sample_document)
        qa_result = aws_ai_service.answer_question(sample_document, "Test question?")
        
        # Both should complete successfully
        assert summary_result is not None
        assert qa_result is not None
        assert summary_result.processing_time > 0
        assert qa_result.processing_time > 0


class TestConfigurationIntegration:
    """Test configuration and settings integration."""
    
    def test_settings_are_applied(self, aws_ai_service):
        """Test that configuration settings are properly applied."""
        from config.settings import settings
        
        # Verify AWS settings are configured
        assert hasattr(settings, 'AWS_REGION')
        assert hasattr(settings, 'USE_AWS_TEXTRACT')
        assert hasattr(settings, 'USE_AWS_BEDROCK')
        assert hasattr(settings, 'USE_AWS_COMPREHEND')
        assert hasattr(settings, 'AWS_BEDROCK_MODEL_ID')
        
        # Verify default values are AWS-focused
        assert settings.USE_AWS_TEXTRACT is True
        assert settings.USE_AWS_BEDROCK is True
        assert settings.USE_AWS_COMPREHEND is True
        assert 'claude' in settings.AWS_BEDROCK_MODEL_ID.lower() or 'titan' in settings.AWS_BEDROCK_MODEL_ID.lower()


# Global service instance tests
class TestGlobalInstances:
    """Test global service instances."""
    
    def test_global_ai_service_instance(self):
        """Test that global ai_service instance works."""
        assert ai_service is not None
        assert isinstance(ai_service, AWSAIService)
        
        # Should be able to get status
        status = ai_service.get_service_status()
        assert isinstance(status, dict)
    
    def test_global_instance_consistency(self):
        """Test that global instances are consistent."""
        # Multiple calls should return the same instance
        service1 = ai_service
        service2 = ai_service
        assert service1 is service2


# Mark tests that require actual AWS credentials
@pytest.mark.integration
@pytest.mark.skipif(not os.getenv('AWS_ACCESS_KEY_ID'), 
                   reason="AWS credentials not configured")
class TestRealAWSIntegration:
    """Tests that require real AWS credentials."""
    
    def test_real_aws_connection(self):
        """Test connection to real AWS services."""
        service = AWSAIService()
        result = service.test_connection()
        # Should return True if AWS is properly configured
        # May return False if credentials are not set up
        assert isinstance(result, bool)
    
    def test_real_service_status(self):
        """Test real AWS service status."""
        service = AWSAIService()
        status = service.get_service_status()
        
        assert isinstance(status, dict)
        assert "available" in status
        assert "services" in status
        
        # If credentials are properly configured, should have some services available
        if status["available"]:
            services = status["services"]
            # At least one service should be available
            assert any(services.values())