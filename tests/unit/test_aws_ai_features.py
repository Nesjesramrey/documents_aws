"""
Unit tests for AWS AI features component.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import streamlit as st

from components.ai_features import AIFeaturesComponent, ai_features_component
from models.document_models import ProcessedDocument
from services.ai_service import SummaryResult, QAResult, ExtractionResult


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
def ai_features_component_mock():
    """Create an AIFeaturesComponent instance for testing."""
    return AIFeaturesComponent()


@pytest.fixture
def mock_st():
    """Mock streamlit components."""
    with patch('components.ai_features.st') as mock_streamlit:
        # Configure common mock returns
        mock_streamlit.selectbox.return_value = "standard"
        mock_streamlit.slider.return_value = 200
        mock_streamlit.button.return_value = False
        mock_streamlit.text_input.return_value = ""
        mock_streamlit.checkbox.return_value = True
        
        # Create proper context manager mocks for columns
        def create_column_mock():
            col_mock = Mock()
            col_mock.__enter__ = Mock(return_value=col_mock)
            col_mock.__exit__ = Mock(return_value=None)
            return col_mock
        
        mock_streamlit.columns.return_value = [create_column_mock(), create_column_mock(), create_column_mock()]
        mock_streamlit.expander.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        yield mock_streamlit


class TestAIFeaturesComponent:
    """Test AIFeaturesComponent class."""
    
    def test_initialization(self):
        """Test AIFeaturesComponent initialization."""
        component = AIFeaturesComponent()
        
        assert component.ai_service is not None
        assert component.aws_idp_service is not None
        assert component.error_handler is not None
        assert component.service_status is not None
    
    @patch('components.ai_features.st')
    def test_render_summary_section_no_button_click(self, mock_st, ai_features_component_mock, sample_document):
        """Test render_summary_section when button is not clicked."""
        # Configure mocks
        mock_st.button.return_value = False
        mock_st.selectbox.return_value = "standard"
        mock_st.slider.return_value = 200
        mock_st.columns.return_value = [Mock(), Mock()]
        
        # Test rendering
        ai_features_component_mock.render_summary_section(sample_document)
        
        # Verify streamlit components were called
        mock_st.subheader.assert_called_with("📝 Document Summary")
        mock_st.selectbox.assert_called()
        mock_st.slider.assert_called()
        mock_st.button.assert_called()
    
    @patch('components.ai_features.st')
    @patch('components.ai_features.SummaryOptions')
    def test_render_summary_section_with_success(self, mock_options, mock_st, ai_features_component_mock, sample_document):
        """Test render_summary_section with successful summary generation."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.selectbox.return_value = "executive"
        mock_st.slider.return_value = 300
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock AI service
        mock_summary_result = SummaryResult(
            summary="Test summary content",
            summary_type="executive",
            word_count=3,
            processing_time=1.5,
            model_used="anthropic.claude-3-sonnet-20240229-v1:0",
            metadata={"compression_ratio": 0.2}
        )
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.generate_summary.return_value = mock_summary_result
        
        # Test rendering
        ai_features_component_mock.render_summary_section(sample_document)
        
        # Verify AI service was called
        ai_features_component_mock.ai_service.generate_summary.assert_called_once()
        
        # Verify success message was shown
        mock_st.success.assert_called_with("✅ Summary generated successfully!")
        mock_st.write.assert_called()
    
    @patch('components.ai_features.st')
    def test_render_summary_section_with_error(self, mock_st, ai_features_component_mock, sample_document):
        """Test render_summary_section with error."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.selectbox.return_value = "standard"
        mock_st.slider.return_value = 200
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock AI service to raise exception
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.generate_summary.side_effect = Exception("Test error")
        
        # Test rendering
        ai_features_component_mock.render_summary_section(sample_document)
        
        # Verify error message was shown
        mock_st.error.assert_called()
    
    @patch('components.ai_features.st')
    def test_render_qa_section_no_question(self, mock_st, ai_features_component_mock, sample_document):
        """Test render_qa_section with no question entered."""
        # Configure mocks
        mock_st.text_input.return_value = ""
        mock_st.button.return_value = False
        mock_st.selectbox.return_value = "standard"
        mock_st.slider.return_value = 2000
        mock_st.expander.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        mock_st.columns.return_value = [Mock(), Mock()]
        
        # Test rendering
        ai_features_component_mock.render_qa_section(sample_document)
        
        # Verify components were called
        mock_st.subheader.assert_called_with("❓ Question & Answer")
        mock_st.text_input.assert_called()
        # Button should be disabled when no question
        mock_st.button.assert_called_with("🔍 Answer Question", type="primary", disabled=True)
    
    @patch('components.ai_features.st')
    @patch('components.ai_features.QAOptions')
    def test_render_qa_section_with_success(self, mock_options, mock_st, ai_features_component_mock, sample_document):
        """Test render_qa_section with successful question answering."""
        # Configure mocks
        mock_st.text_input.return_value = "What is this document about?"
        mock_st.button.return_value = True
        mock_st.selectbox.return_value = "confidence"
        mock_st.slider.return_value = 1500
        mock_st.expander.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock session state
        st.session_state = {}
        
        # Mock AI service
        mock_qa_result = QAResult(
            question="What is this document about?",
            answer="This is a test document",
            processing_time=2.0,
            model_used="anthropic.claude-3-sonnet-20240229-v1:0",
            context_used="Sample context..."
        )
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.answer_question.return_value = mock_qa_result
        
        # Test rendering
        ai_features_component_mock.render_qa_section(sample_document)
        
        # Verify AI service was called
        ai_features_component_mock.ai_service.answer_question.assert_called_once()
        
        # Verify success message was shown
        mock_st.success.assert_called_with("✅ Answer found!")
    
    @patch('components.ai_features.st')
    def test_render_qa_section_with_error(self, mock_st, ai_features_component_mock, sample_document):
        """Test render_qa_section with error."""
        # Configure mocks
        mock_st.text_input.return_value = "Test question?"
        mock_st.button.return_value = True
        mock_st.selectbox.return_value = "standard"
        mock_st.slider.return_value = 2000
        mock_st.expander.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock session state
        st.session_state = {}
        
        # Mock AI service to raise exception
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.answer_question.side_effect = Exception("Test error")
        
        # Test rendering
        ai_features_component_mock.render_qa_section(sample_document)
        
        # Verify error message was shown
        mock_st.error.assert_called()
    
    @patch('components.ai_features.st')
    @patch('components.ai_features.ExtractionOptions')
    def test_render_extraction_section_with_success(self, mock_options, mock_st, ai_features_component_mock, sample_document):
        """Test render_extraction_section with successful extraction."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.selectbox.side_effect = ["entities", "json"]
        mock_st.checkbox.return_value = True
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock AI service
        mock_extraction_result = ExtractionResult(
            extraction_type="entities",
            extracted_data={
                "comprehend_entities": {"entities_by_type": {"PERSON": [{"text": "John", "score": 0.9}]}},
                "sentiment": {"sentiment": "POSITIVE", "positive_score": 0.8},
                "key_phrases": {"top_phrases": ["test phrase"]}
            },
            output_format="json",
            processing_time=3.0,
            services_used=["comprehend", "bedrock"]
        )
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.extract_data.return_value = mock_extraction_result
        
        # Test rendering
        ai_features_component_mock.render_extraction_section(sample_document)
        
        # Verify AI service was called
        ai_features_component_mock.ai_service.extract_data.assert_called_once()
        
        # Verify success message was shown
        mock_st.success.assert_called_with("✅ Data extraction completed!")
    
    @patch('components.ai_features.st')
    def test_render_extraction_section_with_error(self, mock_st, ai_features_component_mock, sample_document):
        """Test render_extraction_section with error."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.selectbox.side_effect = ["entities", "json"]
        mock_st.checkbox.return_value = True
        mock_st.columns.return_value = [Mock(), Mock()]
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock AI service to raise exception
        ai_features_component_mock.ai_service = Mock()
        ai_features_component_mock.ai_service.extract_data.side_effect = Exception("Test error")
        
        # Test rendering
        ai_features_component_mock.render_extraction_section(sample_document)
        
        # Verify error message was shown
        mock_st.error.assert_called()
    
    def test_display_comprehend_extraction(self, ai_features_component_mock):
        """Test _display_comprehend_extraction method."""
        with patch('components.ai_features.st') as mock_st:
            mock_st.columns.return_value = [Mock(), Mock(), Mock(), Mock()]
            
            data = {
                "comprehend_entities": {
                    "entities_by_type": {
                        "PERSON": [{"text": "John", "score": 0.9}]
                    }
                },
                "sentiment": {
                    "sentiment": "POSITIVE",
                    "positive_score": 0.8,
                    "negative_score": 0.1,
                    "neutral_score": 0.1
                },
                "key_phrases": {
                    "top_phrases": ["test phrase", "sample text"]
                }
            }
            
            ai_features_component_mock._display_comprehend_extraction(data)
            
            # Verify streamlit components were called
            mock_st.markdown.assert_called()
            mock_st.write.assert_called()
            mock_st.metric.assert_called()
    
    def test_display_bedrock_extraction_entities(self, ai_features_component_mock):
        """Test _display_bedrock_extraction method with entities."""
        with patch('components.ai_features.st') as mock_st:
            data = {
                "bedrock_entities": '{"people": ["John", "Jane"], "organizations": ["ACME Corp"]}'
            }
            
            ai_features_component_mock._display_bedrock_extraction(data, "entities")
            
            # Verify streamlit components were called
            mock_st.markdown.assert_called_with("#### Amazon Bedrock - Entities")
            mock_st.write.assert_called()
    
    def test_display_bedrock_extraction_structured(self, ai_features_component_mock):
        """Test _display_bedrock_extraction method with structured data."""
        with patch('components.ai_features.st') as mock_st:
            data = {
                "structured_data": {"key": "value", "nested": {"data": "test"}}
            }
            
            ai_features_component_mock._display_bedrock_extraction(data, "structured")
            
            # Verify streamlit components were called
            mock_st.markdown.assert_called_with("#### Structured Data")
            mock_st.json.assert_called_with({"key": "value", "nested": {"data": "test"}})
    
    def test_display_bedrock_extraction_financial(self, ai_features_component_mock):
        """Test _display_bedrock_extraction method with financial data."""
        with patch('components.ai_features.st') as mock_st:
            data = {
                "financial_data": {"amounts": [{"value": "1000", "currency": "USD"}]}
            }
            
            ai_features_component_mock._display_bedrock_extraction(data, "financial")
            
            # Verify streamlit components were called
            mock_st.markdown.assert_called_with("#### Financial Data")
            mock_st.json.assert_called_with({"amounts": [{"value": "1000", "currency": "USD"}]})


class TestAWSIDPMethods:
    """Test AWS IDP specific methods in AIFeaturesComponent."""
    
    @patch('components.ai_features.st')
    def test_render_aws_idp_section_no_file(self, mock_st, ai_features_component_mock):
        """Test render_aws_idp_section with no file provided."""
        # Configure mocks
        mock_st.columns.return_value = [Mock(), Mock(), Mock(), Mock()]
        
        # Test with empty file path
        ai_features_component_mock.render_aws_idp_section("")
        
        # Should still render service status
        mock_st.subheader.assert_called()
    
    @patch('components.ai_features.st')
    def test_render_quick_aws_pipeline_success(self, mock_st, ai_features_component_mock):
        """Test render_quick_aws_pipeline with success."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        mock_st.columns.return_value = [Mock(), Mock(), Mock()]
        
        # Mock session state
        st.session_state = {}
        
        # Mock AWS IDP service
        from services.aws_idp_service import IDPResult
        mock_result = IDPResult(
            document_info={"filename": "test.pdf"},
            textract_data={"text": "Sample text", "text_length": 11},
            bedrock_data={"summary": {"text": "Test summary", "word_count": 2}},
            comprehend_data={"sentiment": {"sentiment": "POSITIVE"}},
            processing_time=5.0
        )
        ai_features_component_mock.aws_idp_service = Mock()
        ai_features_component_mock.aws_idp_service.create_basic_pipeline.return_value = mock_result
        
        # Test rendering
        ai_features_component_mock.render_quick_aws_pipeline("test.pdf")
        
        # Verify AWS IDP service was called
        ai_features_component_mock.aws_idp_service.create_basic_pipeline.assert_called_once_with("test.pdf")
        
        # Verify success message was shown
        mock_st.success.assert_called_with("✅ AWS IDP pipeline completed!")
    
    @patch('components.ai_features.st')
    def test_render_quick_aws_pipeline_error(self, mock_st, ai_features_component_mock):
        """Test render_quick_aws_pipeline with error."""
        # Configure mocks
        mock_st.button.return_value = True
        mock_st.spinner.return_value = Mock(__enter__=Mock(), __exit__=Mock())
        
        # Mock AWS IDP service to raise exception
        ai_features_component_mock.aws_idp_service = Mock()
        ai_features_component_mock.aws_idp_service.create_basic_pipeline.side_effect = Exception("Test error")
        
        # Test rendering
        ai_features_component_mock.render_quick_aws_pipeline("test.pdf")
        
        # Verify error message was shown
        mock_st.error.assert_called()


class TestServiceStatusMethods:
    """Test service status related methods."""
    
    @patch('components.ai_features.st')
    def test_render_service_status(self, mock_st, ai_features_component_mock):
        """Test _render_service_status method."""
        # Configure mocks
        mock_st.columns.return_value = [Mock(), Mock(), Mock(), Mock()]
        
        # Mock service status
        ai_features_component_mock.service_status = {
            'service_tests': {
                'textract': True,
                'bedrock': False,
                'comprehend': True,
                's3': False
            }
        }
        
        # Test rendering
        ai_features_component_mock._render_service_status()
        
        # Verify streamlit components were called
        mock_st.subheader.assert_called_with("Service Status")
        mock_st.metric.assert_called()
    
    def test_check_services_available_true(self, ai_features_component_mock):
        """Test _check_services_available when services are available."""
        ai_features_component_mock.service_status = {
            'service_tests': {
                'textract': True,
                'bedrock': False,
                'comprehend': False,
                's3': False
            }
        }
        
        result = ai_features_component_mock._check_services_available()
        assert result is True
    
    def test_check_services_available_false(self, ai_features_component_mock):
        """Test _check_services_available when no services are available."""
        ai_features_component_mock.service_status = {
            'service_tests': {
                'textract': False,
                'bedrock': False,
                'comprehend': False,
                's3': False
            }
        }
        
        result = ai_features_component_mock._check_services_available()
        assert result is False


class TestGlobalInstance:
    """Test global ai_features_component instance."""
    
    def test_global_instance_exists(self):
        """Test that global ai_features_component instance exists."""
        assert ai_features_component is not None
        assert isinstance(ai_features_component, AIFeaturesComponent)
    
    def test_global_instance_has_services(self):
        """Test that global instance has required services."""
        assert ai_features_component.ai_service is not None
        assert ai_features_component.aws_idp_service is not None
        assert ai_features_component.error_handler is not None


# Performance and edge case tests
class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_empty_extraction_data(self, ai_features_component_mock):
        """Test extraction display methods with empty data."""
        with patch('components.ai_features.st') as mock_st:
            # Test with empty data
            ai_features_component_mock._display_comprehend_extraction({})
            ai_features_component_mock._display_bedrock_extraction({}, "entities")
            
            # Should not raise exceptions
            assert True
    
    def test_invalid_json_in_bedrock_entities(self, ai_features_component_mock):
        """Test bedrock extraction with invalid JSON."""
        with patch('components.ai_features.st') as mock_st:
            data = {
                "bedrock_entities": "invalid json string"
            }
            
            # Should handle invalid JSON gracefully
            ai_features_component_mock._display_bedrock_extraction(data, "entities")
            
            # Should fall back to text display
            mock_st.text.assert_called_with("invalid json string")