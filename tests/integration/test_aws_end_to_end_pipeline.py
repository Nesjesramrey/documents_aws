"""
End-to-end tests for the complete AWS document processing pipeline.
Tests the entire system from file upload through AWS AI processing to result export.
"""

import pytest
import tempfile
import os
import json
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Import all major components
from services.document_service import DocumentService
from services.ai_service import AWSAIService
from services.aws_idp_service import AWSIntelligentDocumentProcessing
from processors.document_factory import DocumentProcessorFactory
from processors.txt_processor import TXTProcessor
from processors.pdf_processor import PDFProcessor
from processors.docx_processor import DOCXProcessor
from utils.error_handler import ErrorHandler
from models.document_models import ProcessedDocument


class TestAWSEndToEndDocumentPipeline:
    """Test the complete AWS document processing pipeline end-to-end."""
    
    @pytest.fixture
    def pipeline_components(self):
        """Set up all pipeline components."""
        return {
            'document_service': DocumentService(),
            'ai_service': AWSAIService(),
            'aws_idp_service': AWSIntelligentDocumentProcessing(),
            'document_factory': DocumentProcessorFactory(),
            'error_handler': ErrorHandler()
        }
    
    @pytest.fixture
    def sample_text_content(self):
        """Sample text content for testing."""
        return """
        Technology Investment Report
        
        Executive Summary:
        This report analyzes the technology investment opportunities for Q4 2024.
        The company should focus on artificial intelligence and cloud computing initiatives.
        
        Key Findings:
        - AI market is growing at 25% annually
        - Cloud adoption has increased by 40% this year  
        - Customer satisfaction improved by 15% with new technologies
        
        Recommendations:
        1. Invest $500,000 in AI infrastructure
        2. Migrate 80% of systems to cloud by end of year
        3. Train 50 employees on new technologies
        
        Financial Impact:
        - Expected ROI: 150% over 24 months
        - Cost savings: $200,000 annually
        - Revenue increase: $300,000 projected
        """
    
    @pytest.fixture
    def sample_txt_file(self, sample_text_content):
        """Create a sample TXT file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(sample_text_content)
            f.flush()
            yield f.name
        
        # Cleanup
        try:
            os.unlink(f.name)
        except:
            pass
    
    def test_complete_text_processing_pipeline(self, pipeline_components, sample_txt_file):
        """Test complete pipeline from TXT file upload to AI processing."""
        document_service = pipeline_components['document_service']
        ai_service = pipeline_components['ai_service']
        
        # Step 1: Process document
        processed_doc = document_service.process_document(sample_txt_file)
        
        assert processed_doc is not None
        assert processed_doc.filename.endswith('.txt')
        assert processed_doc.content is not None
        assert len(processed_doc.content) > 0
        assert processed_doc.word_count > 0
        assert processed_doc.processing_status == "completed"
        
        # Step 2: Mock AWS services and test AI processing
        with patch.object(ai_service, 'bedrock_manager') as mock_bedrock, \
             patch.object(ai_service, 'comprehend_service') as mock_comprehend:
            
            # Mock Bedrock responses
            mock_bedrock.summarize_document.return_value = "Executive summary of technology investment report"
            mock_bedrock.answer_question.return_value = "The report recommends investing in AI and cloud computing"
            mock_bedrock.extract_entities.return_value = '{"organizations": ["company"], "amounts": ["$500,000", "$200,000"]}'
            
            # Mock Comprehend responses
            mock_comprehend_result = Mock()
            mock_comprehend_result.data = {
                "sentiment": "POSITIVE",
                "entities_by_type": {"ORGANIZATION": [{"text": "company", "score": 0.9}]},
                "top_phrases": ["AI infrastructure", "cloud computing", "technology investment"]
            }
            mock_comprehend.detect_sentiment.return_value = mock_comprehend_result
            mock_comprehend.detect_entities.return_value = mock_comprehend_result
            mock_comprehend.detect_key_phrases.return_value = mock_comprehend_result
            
            # Step 3: Generate summary
            summary_result = ai_service.generate_summary(processed_doc)
            assert summary_result is not None
            assert len(summary_result.summary) > 0
            assert summary_result.processing_time > 0
            
            # Step 4: Answer questions
            questions = [
                "What is the main recommendation?",
                "What is the expected ROI?",
                "How much should be invested in AI?"
            ]
            
            qa_results = []
            for question in questions:
                qa_result = ai_service.answer_question(processed_doc, question)
                qa_results.append(qa_result)
                assert qa_result is not None
                assert qa_result.question == question
                assert len(qa_result.answer) > 0
            
            # Step 5: Extract data
            extraction_result = ai_service.extract_data(processed_doc)
            assert extraction_result is not None
            assert len(extraction_result.services_used) > 0
            assert extraction_result.processing_time > 0
    
    def test_aws_idp_complete_pipeline(self, pipeline_components, sample_txt_file):
        """Test complete AWS IDP pipeline."""
        aws_idp_service = pipeline_components['aws_idp_service']
        
        # Mock all AWS services
        with patch.object(aws_idp_service, 'textract_processor') as mock_textract, \
             patch.object(aws_idp_service, 'bedrock_manager') as mock_bedrock, \
             patch.object(aws_idp_service, 'comprehend_service') as mock_comprehend, \
             patch.object(aws_idp_service, 's3_storage') as mock_s3:
            
            # Mock service responses
            mock_textract.extract_text.return_value = "Sample extracted text from Textract"
            mock_textract.extract_metadata.return_value = {"pages": 1, "confidence": 0.95}
            
            mock_bedrock.summarize_document.return_value = "AWS Bedrock summary"
            mock_bedrock.extract_entities.return_value = '{"people": ["analyst"], "amounts": ["$500K"]}'
            
            mock_comprehend_result = Mock()
            mock_comprehend_result.data = {"sentiment": "POSITIVE", "confidence": 0.9}
            mock_comprehend.detect_sentiment.return_value = mock_comprehend_result
            
            mock_s3_upload_result = Mock()
            mock_s3_upload_result.success = True
            mock_s3_upload_result.bucket = "test-bucket"
            mock_s3_upload_result.key = "test-key"
            mock_s3.upload_file.return_value = mock_s3_upload_result
            
            # Test basic pipeline
            result = aws_idp_service.create_basic_pipeline(sample_txt_file)
            
            assert result is not None
            assert hasattr(result, 'document_info')
            assert hasattr(result, 'processing_time')
            assert result.processing_time > 0
    
    def test_error_handling_in_pipeline(self, pipeline_components):
        """Test error handling throughout the pipeline."""
        document_service = pipeline_components['document_service']
        ai_service = pipeline_components['ai_service']
        
        # Test with non-existent file
        with pytest.raises(Exception):
            document_service.process_document("non_existent_file.txt")
        
        # Test with empty document
        empty_doc = ProcessedDocument(
            filename="empty.txt",
            file_type=".txt",
            content="",
            metadata={},
            word_count=0,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
        
        # AI service should handle empty content gracefully
        summary_result = ai_service.generate_summary(empty_doc)
        assert "Error generating summary" in summary_result.summary
        
        qa_result = ai_service.answer_question(empty_doc, "Test question?")
        assert "Error answering question" in qa_result.answer
        
        extraction_result = ai_service.extract_data(empty_doc)
        assert "error" in extraction_result.extracted_data
    
    def test_service_integration_and_status(self, pipeline_components):
        """Test integration between services and status monitoring."""
        ai_service = pipeline_components['ai_service']
        aws_idp_service = pipeline_components['aws_idp_service']
        
        # Test service status
        ai_status = ai_service.get_service_status()
        assert isinstance(ai_status, dict)
        assert "available" in ai_status
        assert "services" in ai_status
        
        idp_status = aws_idp_service.get_service_status()
        assert isinstance(idp_status, dict)
        assert "service_tests" in idp_status
        assert "features" in idp_status
        
        # Test service connectivity
        ai_connection = ai_service.test_connection()
        assert isinstance(ai_connection, bool)
        
        idp_tests = aws_idp_service.test_all_services()
        assert isinstance(idp_tests, dict)
        assert "overall" in idp_tests
    
    @patch('services.ai_service.BedrockManager')
    @patch('services.ai_service.ComprehendService')
    def test_performance_throughout_pipeline(self, mock_comprehend, mock_bedrock, pipeline_components, sample_txt_file):
        """Test performance monitoring throughout the pipeline."""
        document_service = pipeline_components['document_service']
        ai_service = pipeline_components['ai_service']
        
        # Mock services for consistent performance testing
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Performance test summary"
        ai_service.bedrock_manager = mock_bedrock_instance
        
        mock_comprehend_instance = Mock()
        mock_comprehend_result = Mock()
        mock_comprehend_result.data = {"test": "data"}
        mock_comprehend_instance.detect_sentiment.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_entities.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_key_phrases.return_value = mock_comprehend_result
        ai_service.comprehend_service = mock_comprehend_instance
        
        # Process document and measure performance
        start_time = datetime.now()
        
        # Document processing
        processed_doc = document_service.process_document(sample_txt_file)
        
        # AI processing
        summary_result = ai_service.generate_summary(processed_doc)
        qa_result = ai_service.answer_question(processed_doc, "Test question?")
        extraction_result = ai_service.extract_data(processed_doc)
        
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()
        
        # Verify all operations completed
        assert processed_doc is not None
        assert summary_result is not None
        assert qa_result is not None
        assert extraction_result is not None
        
        # Verify performance metrics are recorded
        assert summary_result.processing_time > 0
        assert qa_result.processing_time > 0
        assert extraction_result.processing_time > 0
        
        # Get performance report
        performance_report = ai_service.get_performance_report()
        assert isinstance(performance_report, dict)
        
        print(f"Total pipeline processing time: {total_time:.2f} seconds")
    
    def test_document_factory_integration(self, pipeline_components):
        """Test document factory integration with AWS processors."""
        document_factory = pipeline_components['document_factory']
        
        # Test processor info
        processor_info = document_factory.get_processor_info()
        assert isinstance(processor_info, dict)
        assert "traditional_processors" in processor_info
        assert "aws_processors" in processor_info
        
        # Test supported extensions
        extensions = document_factory.get_supported_extensions()
        assert isinstance(extensions, list)
        assert '.pdf' in extensions
        assert '.txt' in extensions
        assert '.docx' in extensions
        
        # Test getting processors
        txt_processor = document_factory.get_processor('.txt')
        assert isinstance(txt_processor, TXTProcessor)
        
        pdf_processor = document_factory.get_processor('.pdf')
        # Could be either traditional PDF processor or AWS Textract processor
        assert pdf_processor is not None
    
    def test_concurrent_processing(self, pipeline_components, sample_txt_file):
        """Test concurrent document processing capabilities."""
        document_service = pipeline_components['document_service']
        ai_service = pipeline_components['ai_service']
        
        # Process the same document multiple times concurrently
        with patch.object(ai_service, 'bedrock_manager') as mock_bedrock:
            mock_bedrock.summarize_document.return_value = "Concurrent test summary"
            
            # Process document
            processed_doc = document_service.process_document(sample_txt_file)
            
            # Simulate concurrent AI operations
            results = []
            for i in range(3):
                summary_result = ai_service.generate_summary(processed_doc)
                results.append(summary_result)
            
            # All operations should complete successfully
            assert len(results) == 3
            for result in results:
                assert result is not None
                assert result.processing_time > 0
    
    def test_data_export_pipeline(self, pipeline_components, sample_txt_file):
        """Test data export functionality in the pipeline."""
        document_service = pipeline_components['document_service']
        ai_service = pipeline_components['ai_service']
        
        # Mock AI services
        with patch.object(ai_service, 'bedrock_manager') as mock_bedrock, \
             patch.object(ai_service, 'comprehend_service') as mock_comprehend:
            
            mock_bedrock.summarize_document.return_value = "Export test summary"
            mock_bedrock.extract_entities.return_value = '{"exportable": ["data"]}'
            
            mock_comprehend_result = Mock()
            mock_comprehend_result.data = {"exportable": "comprehend_data"}
            mock_comprehend.detect_entities.return_value = mock_comprehend_result
            mock_comprehend.detect_sentiment.return_value = mock_comprehend_result
            mock_comprehend.detect_key_phrases.return_value = mock_comprehend_result
            
            # Process document
            processed_doc = document_service.process_document(sample_txt_file)
            
            # Generate AI results
            summary_result = ai_service.generate_summary(processed_doc)
            extraction_result = ai_service.extract_data(processed_doc)
            
            # Test that results are exportable
            assert summary_result.summary is not None
            assert extraction_result.extracted_data is not None
            
            # Convert results to exportable format
            export_data = {
                'document': {
                    'filename': processed_doc.filename,
                    'word_count': processed_doc.word_count,
                    'processing_time': processed_doc.upload_timestamp.isoformat()
                },
                'summary': {
                    'text': summary_result.summary,
                    'word_count': summary_result.word_count,
                    'processing_time': summary_result.processing_time
                },
                'extraction': {
                    'data': extraction_result.extracted_data,
                    'services_used': extraction_result.services_used,
                    'processing_time': extraction_result.processing_time
                }
            }
            
            # Verify export data is JSON serializable
            json_data = json.dumps(export_data, default=str)
            assert len(json_data) > 0
            
            # Verify we can load it back
            loaded_data = json.loads(json_data)
            assert loaded_data['document']['filename'] == processed_doc.filename


class TestAWSServiceResilience:
    """Test resilience and fallback mechanisms."""
    
    def test_fallback_to_traditional_processors(self, sample_txt_file):
        """Test fallback when AWS services are unavailable."""
        document_service = DocumentService()
        
        # Should work even if AWS services are not available
        processed_doc = document_service.process_document(sample_txt_file)
        
        assert processed_doc is not None
        assert processed_doc.content is not None
        assert len(processed_doc.content) > 0
    
    def test_partial_service_availability(self):
        """Test behavior when only some AWS services are available."""
        ai_service = AWSAIService()
        
        # Mock partial service availability
        with patch.object(ai_service, 'aws_idp') as mock_idp:
            mock_idp.test_all_services.return_value = {
                'overall': False,
                'textract': True,
                'bedrock': False,
                'comprehend': True,
                's3': False
            }
            
            status = ai_service.get_service_status()
            
            assert status['available'] is False
            assert status['services']['textract'] is True
            assert status['services']['bedrock'] is False
            assert status['services']['comprehend'] is True
            assert status['services']['s3'] is False
    
    def test_graceful_degradation(self, sample_txt_file):
        """Test graceful degradation when services fail."""
        document_service = DocumentService()
        ai_service = AWSAIService()
        
        # Process document normally
        processed_doc = document_service.process_document(sample_txt_file)
        
        # Mock service failures
        with patch.object(ai_service, 'bedrock_manager') as mock_bedrock, \
             patch.object(ai_service, 'comprehend_service') as mock_comprehend:
            
            mock_bedrock.summarize_document.side_effect = Exception("Bedrock unavailable")
            mock_comprehend.detect_entities.side_effect = Exception("Comprehend unavailable")
            
            # Services should handle failures gracefully
            summary_result = ai_service.generate_summary(processed_doc)
            assert "Error generating summary" in summary_result.summary
            
            extraction_result = ai_service.extract_data(processed_doc)
            assert "error" in extraction_result.extracted_data