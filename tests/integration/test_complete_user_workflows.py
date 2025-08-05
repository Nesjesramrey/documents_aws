"""
Integration tests for complete user workflows.
Tests the entire application flow from document upload to AI processing.
"""

import pytest
import tempfile
import os
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.document_service import DocumentService
from services.ai_service import AIService
from models.document_models import ProcessedDocument
from utils.error_handler import ErrorHandler


class TestCompleteDocumentProcessingWorkflow:
    """Test complete document processing workflow from upload to AI analysis."""
    
    @pytest.fixture
    def services(self):
        """Create service instances for testing."""
        return {
            'document': DocumentService(),
            'ai': AIService(),
            'error_handler': ErrorHandler()
        }
    
    @pytest.fixture
    def sample_files(self):
        """Create sample files for testing."""
        return {
            'txt': {
                'name': 'test_document.txt',
                'content': b'This is a comprehensive test document for workflow testing. It contains multiple sentences and paragraphs to ensure proper processing. The document discusses artificial intelligence, machine learning, and natural language processing technologies.',
                'expected_words': 30
            },
            'pdf_content': 'Sample PDF content for testing document processing workflows.',
            'docx_content': 'Sample DOCX content with structured data and formatting.'
        }
    
    def test_complete_txt_workflow(self, services, sample_files):
        """Test complete workflow with TXT file."""
        document_service = services['document']
        ai_service = services['ai']
        
        # Step 1: Upload and process document
        file_data = BytesIO(sample_files['txt']['content'])
        filename = sample_files['txt']['name']
        
        processed_doc = document_service.process_document(file_data, filename)
        
        # Verify document processing
        assert processed_doc is not None
        assert processed_doc.filename == filename
        assert processed_doc.file_type == 'txt'
        assert processed_doc.word_count >= sample_files['txt']['expected_words']
        assert len(processed_doc.content) > 0
        assert processed_doc.processing_status == 'completed'
        
        # Step 2: Generate summary
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "This document discusses AI and ML technologies."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            summary_result = ai_service.generate_summary(processed_doc)
            
            assert summary_result is not None
            assert summary_result.summary == "This document discusses AI and ML technologies."
            assert summary_result.processing_time > 0
            assert summary_result.timestamp is not None
        
        # Step 3: Answer questions
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "The document discusses artificial intelligence and machine learning."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            qa_result = ai_service.answer_question(processed_doc, "What does this document discuss?")
            
            assert qa_result is not None
            assert qa_result.answer == "The document discusses artificial intelligence and machine learning."
            assert qa_result.question == "What does this document discuss?"
            assert qa_result.processing_time > 0
        
        # Step 4: Extract structured data
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = '{"technologies": ["AI", "ML", "NLP"], "topics": ["artificial intelligence", "machine learning"]}'
            mock_langchain.create_extraction_chain.return_value = mock_chain
            
            extraction_result = ai_service.extract_data(processed_doc)
            
            assert extraction_result is not None
            assert "technologies" in extraction_result.extracted_data
            assert "topics" in extraction_result.extracted_data
            assert extraction_result.processing_time > 0
    
    def test_workflow_with_error_recovery(self, services, sample_files):
        """Test workflow with error scenarios and recovery."""
        document_service = services['document']
        ai_service = services['ai']
        error_handler = services['error_handler']
        
        # Step 1: Process document successfully
        file_data = BytesIO(sample_files['txt']['content'])
        processed_doc = document_service.process_document(file_data, sample_files['txt']['name'])
        
        assert processed_doc is not None
        
        # Step 2: Simulate AI service failure and recovery
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            # First attempt fails
            mock_chain = Mock()
            mock_chain.run.side_effect = Exception("API rate limit exceeded")
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            with pytest.raises(Exception) as exc_info:
                ai_service.generate_summary(processed_doc)
            
            # Verify error handling
            error_message = error_handler.handle_ai_error(exc_info.value)
            assert "rate limit" in error_message.lower()
            
            # Second attempt succeeds (simulating retry)
            mock_chain.run.side_effect = None
            mock_chain.run.return_value = "Summary generated successfully after retry."
            
            summary_result = ai_service.generate_summary(processed_doc)
            assert summary_result.summary == "Summary generated successfully after retry."
    
    def test_concurrent_workflow_processing(self, services, sample_files):
        """Test concurrent processing of multiple documents."""
        import threading
        import time
        
        document_service = services['document']
        ai_service = services['ai']
        
        results = []
        errors = []
        
        def process_document_workflow(doc_id):
            try:
                # Create unique document content
                content = f"Document {doc_id}: {sample_files['txt']['content'].decode()}"
                file_data = BytesIO(content.encode())
                filename = f"test_doc_{doc_id}.txt"
                
                # Process document
                processed_doc = document_service.process_document(file_data, filename)
                
                # Mock AI processing
                with patch.object(ai_service, 'langchain_manager') as mock_langchain:
                    mock_chain = Mock()
                    mock_chain.run.return_value = f"Summary for document {doc_id}"
                    mock_langchain.create_custom_chain.return_value = mock_chain
                    
                    # Add small delay to simulate processing
                    time.sleep(0.1)
                    
                    summary_result = ai_service.generate_summary(processed_doc)
                    
                    results.append({
                        'doc_id': doc_id,
                        'document': processed_doc,
                        'summary': summary_result
                    })
                    
            except Exception as e:
                errors.append({'doc_id': doc_id, 'error': str(e)})
        
        # Start multiple threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=process_document_workflow, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        # Verify results
        assert len(errors) == 0, f"Errors occurred: {errors}"
        assert len(results) == 3
        
        for result in results:
            assert result['document'] is not None
            assert result['summary'] is not None
            assert f"document {result['doc_id']}" in result['summary'].summary.lower()
    
    def test_large_document_workflow(self, services):
        """Test workflow with large document."""
        document_service = services['document']
        ai_service = services['ai']
        
        # Create large document (simulate 5000 words)
        large_content = "This is a test sentence. " * 1000  # Approximately 5000 words
        file_data = BytesIO(large_content.encode())
        filename = "large_document.txt"
        
        # Process large document
        processed_doc = document_service.process_document(file_data, filename)
        
        assert processed_doc is not None
        assert processed_doc.word_count >= 4000  # Allow some variance
        assert len(processed_doc.content) > 10000  # Should be substantial
        
        # Test AI processing with large document
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "This is a comprehensive summary of the large document."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            summary_result = ai_service.generate_summary(processed_doc)
            
            assert summary_result is not None
            assert len(summary_result.summary) > 0
            
            # Verify that the chain was called with the full content
            mock_chain.run.assert_called_once()
            call_args = mock_chain.run.call_args
            assert len(call_args[0][0]['text']) > 10000  # Full content was passed
    
    def test_multi_format_workflow(self, services, sample_files):
        """Test workflow with multiple document formats."""
        document_service = services['document']
        ai_service = services['ai']
        
        # Test different file formats
        test_files = [
            ('test.txt', sample_files['txt']['content']),
            ('test.pdf', b'%PDF-1.4 fake pdf content'),  # Simplified for testing
            ('test.docx', b'PK fake docx content')  # Simplified for testing
        ]
        
        processed_docs = []
        
        for filename, content in test_files:
            file_data = BytesIO(content)
            
            try:
                # Some formats might fail due to mocking, that's expected
                processed_doc = document_service.process_document(file_data, filename)
                processed_docs.append(processed_doc)
            except Exception:
                # Expected for mocked PDF/DOCX content
                continue
        
        # At least TXT should work
        assert len(processed_docs) >= 1
        
        # Test AI processing on successfully processed documents
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "Multi-format document summary."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            for doc in processed_docs:
                summary_result = ai_service.generate_summary(doc)
                assert summary_result is not None
                assert summary_result.summary == "Multi-format document summary."


class TestEndToEndUserScenarios:
    """Test complete end-to-end user scenarios."""
    
    @pytest.fixture
    def app_services(self):
        """Create all application services."""
        return {
            'document': DocumentService(),
            'ai': AIService(),
            'error_handler': ErrorHandler()
        }
    
    def test_research_workflow_scenario(self, app_services):
        """Test a research workflow scenario."""
        document_service = app_services['document']
        ai_service = app_services['ai']
        
        # Scenario: User uploads research paper and wants to analyze it
        research_content = """
        Abstract: This paper presents a comprehensive analysis of machine learning algorithms
        in natural language processing applications. We examine various approaches including
        supervised learning, unsupervised learning, and reinforcement learning techniques.
        
        Introduction: Natural language processing (NLP) has become increasingly important
        in modern AI applications. This study focuses on the effectiveness of different
        machine learning approaches in solving NLP problems.
        
        Methodology: We conducted experiments using multiple datasets and evaluated
        performance using standard metrics including accuracy, precision, and recall.
        
        Results: Our findings indicate that transformer-based models achieve superior
        performance compared to traditional approaches, with BERT showing 95% accuracy
        on sentiment analysis tasks.
        
        Conclusion: The research demonstrates the effectiveness of modern ML techniques
        in NLP applications and provides guidelines for practitioners.
        """
        
        # Step 1: Upload research paper
        file_data = BytesIO(research_content.encode())
        processed_doc = document_service.process_document(file_data, "research_paper.txt")
        
        assert processed_doc is not None
        assert "machine learning" in processed_doc.content.lower()
        assert processed_doc.word_count > 100
        
        # Step 2: Generate executive summary
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "This research paper analyzes ML algorithms in NLP, finding that transformer models like BERT achieve 95% accuracy in sentiment analysis."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            summary = ai_service.generate_summary(processed_doc)
            assert "transformer" in summary.summary.lower()
            assert "95%" in summary.summary
        
        # Step 3: Ask specific research questions
        research_questions = [
            "What is the main finding of this research?",
            "What accuracy did BERT achieve?",
            "What datasets were used in the study?"
        ]
        
        expected_answers = [
            "Transformer-based models achieve superior performance, with BERT showing 95% accuracy.",
            "BERT achieved 95% accuracy on sentiment analysis tasks.",
            "The study used multiple datasets for evaluation, though specific names are not mentioned in this excerpt."
        ]
        
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.side_effect = expected_answers
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            for i, question in enumerate(research_questions):
                qa_result = ai_service.answer_question(processed_doc, question)
                assert qa_result.answer == expected_answers[i]
                assert qa_result.question == question
        
        # Step 4: Extract structured data
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = '''
            {
                "techniques": ["supervised learning", "unsupervised learning", "reinforcement learning"],
                "models": ["BERT", "transformer-based models"],
                "metrics": ["accuracy", "precision", "recall"],
                "results": {"BERT_accuracy": "95%", "task": "sentiment analysis"},
                "domains": ["natural language processing", "machine learning"]
            }
            '''
            mock_langchain.create_extraction_chain.return_value = mock_chain
            
            extraction = ai_service.extract_data(processed_doc)
            extracted_data = extraction.extracted_data
            
            assert "techniques" in extracted_data
            assert "BERT" in str(extracted_data)
            assert "95%" in str(extracted_data)
    
    def test_business_document_workflow(self, app_services):
        """Test business document analysis workflow."""
        document_service = app_services['document']
        ai_service = app_services['ai']
        
        # Scenario: Business user analyzes quarterly report
        business_content = """
        Q3 2024 Quarterly Report
        
        Executive Summary:
        Our company achieved strong performance in Q3 2024, with revenue growth of 15%
        compared to the same period last year. Total revenue reached $2.5 million.
        
        Key Metrics:
        - Revenue: $2.5M (15% YoY growth)
        - Profit Margin: 22%
        - Customer Acquisition: 1,200 new customers
        - Employee Count: 150 (10% increase)
        
        Challenges:
        - Supply chain disruptions affected 5% of orders
        - Increased competition in the market
        - Rising operational costs
        
        Opportunities:
        - Expansion into European markets
        - New product line launch planned for Q4
        - Strategic partnerships under negotiation
        
        Financial Outlook:
        We project continued growth in Q4 with expected revenue of $2.8M.
        """
        
        # Process business document
        file_data = BytesIO(business_content.encode())
        processed_doc = document_service.process_document(file_data, "q3_report.txt")
        
        assert processed_doc is not None
        assert "revenue" in processed_doc.content.lower()
        
        # Generate business summary
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "Q3 2024 showed strong performance with 15% revenue growth to $2.5M, 22% profit margin, and 1,200 new customers acquired."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            summary = ai_service.generate_summary(processed_doc)
            assert "15%" in summary.summary
            assert "$2.5M" in summary.summary
        
        # Ask business-specific questions
        business_questions = [
            "What was the revenue growth rate?",
            "How many new customers were acquired?",
            "What are the main challenges mentioned?"
        ]
        
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.side_effect = [
                "The revenue growth rate was 15% year-over-year.",
                "1,200 new customers were acquired in Q3 2024.",
                "Main challenges include supply chain disruptions, increased competition, and rising operational costs."
            ]
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            for question in business_questions:
                qa_result = ai_service.answer_question(processed_doc, question)
                assert qa_result.answer is not None
                assert len(qa_result.answer) > 0
        
        # Extract business metrics
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = '''
            {
                "financial_metrics": {
                    "revenue": "$2.5M",
                    "growth_rate": "15%",
                    "profit_margin": "22%",
                    "q4_projection": "$2.8M"
                },
                "operational_metrics": {
                    "new_customers": 1200,
                    "employee_count": 150,
                    "employee_growth": "10%"
                },
                "challenges": ["supply chain disruptions", "increased competition", "rising operational costs"],
                "opportunities": ["European expansion", "new product line", "strategic partnerships"]
            }
            '''
            mock_langchain.create_extraction_chain.return_value = mock_chain
            
            extraction = ai_service.extract_data(processed_doc)
            extracted_data = extraction.extracted_data
            
            assert "financial_metrics" in extracted_data
            assert "operational_metrics" in extracted_data
            assert "$2.5M" in str(extracted_data)
    
    def test_educational_content_workflow(self, app_services):
        """Test educational content analysis workflow."""
        document_service = app_services['document']
        ai_service = app_services['ai']
        
        # Scenario: Teacher analyzes educational material
        educational_content = """
        Chapter 5: Introduction to Photosynthesis
        
        Learning Objectives:
        By the end of this chapter, students will be able to:
        1. Define photosynthesis and explain its importance
        2. Identify the reactants and products of photosynthesis
        3. Describe the two main stages of photosynthesis
        4. Explain the role of chlorophyll in capturing light energy
        
        What is Photosynthesis?
        Photosynthesis is the process by which plants, algae, and some bacteria
        convert light energy (usually from the sun) into chemical energy stored
        in glucose molecules. This process is essential for life on Earth as it
        produces oxygen and serves as the foundation of most food chains.
        
        The Photosynthesis Equation:
        6CO2 + 6H2O + light energy → C6H12O6 + 6O2
        
        Key Concepts:
        - Chloroplasts: Organelles where photosynthesis occurs
        - Chlorophyll: Green pigment that captures light energy
        - Light-dependent reactions: Occur in the thylakoids
        - Light-independent reactions (Calvin cycle): Occur in the stroma
        
        Review Questions:
        1. What are the reactants of photosynthesis?
        2. Where does photosynthesis occur in plant cells?
        3. Why is photosynthesis important for life on Earth?
        """
        
        # Process educational document
        file_data = BytesIO(educational_content.encode())
        processed_doc = document_service.process_document(file_data, "photosynthesis_chapter.txt")
        
        assert processed_doc is not None
        assert "photosynthesis" in processed_doc.content.lower()
        
        # Generate educational summary
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = "This chapter introduces photosynthesis, explaining how plants convert light energy into chemical energy, producing glucose and oxygen through reactions in chloroplasts."
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            summary = ai_service.generate_summary(processed_doc)
            assert "photosynthesis" in summary.summary.lower()
            assert "chloroplasts" in summary.summary.lower()
        
        # Answer student questions
        student_questions = [
            "What is the chemical equation for photosynthesis?",
            "Where does photosynthesis happen in the cell?",
            "What is the role of chlorophyll?"
        ]
        
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.side_effect = [
                "The chemical equation is: 6CO2 + 6H2O + light energy → C6H12O6 + 6O2",
                "Photosynthesis occurs in chloroplasts, specifically in the thylakoids and stroma.",
                "Chlorophyll is the green pigment that captures light energy for photosynthesis."
            ]
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            for question in student_questions:
                qa_result = ai_service.answer_question(processed_doc, question)
                assert qa_result.answer is not None
                assert len(qa_result.answer) > 0
        
        # Extract educational concepts
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.return_value = '''
            {
                "learning_objectives": [
                    "Define photosynthesis and explain its importance",
                    "Identify the reactants and products of photosynthesis",
                    "Describe the two main stages of photosynthesis",
                    "Explain the role of chlorophyll in capturing light energy"
                ],
                "key_terms": ["photosynthesis", "chloroplasts", "chlorophyll", "thylakoids", "stroma"],
                "chemical_equation": "6CO2 + 6H2O + light energy → C6H12O6 + 6O2",
                "reactants": ["CO2", "H2O", "light energy"],
                "products": ["C6H12O6", "O2"],
                "locations": ["chloroplasts", "thylakoids", "stroma"]
            }
            '''
            mock_langchain.create_extraction_chain.return_value = mock_chain
            
            extraction = ai_service.extract_data(processed_doc)
            extracted_data = extraction.extracted_data
            
            assert "learning_objectives" in extracted_data
            assert "key_terms" in extracted_data
            assert "photosynthesis" in str(extracted_data)


class TestWorkflowPerformanceAndScaling:
    """Test workflow performance and scaling characteristics."""
    
    @pytest.fixture
    def performance_services(self):
        """Create services for performance testing."""
        return {
            'document': DocumentService(),
            'ai': AIService()
        }
    
    def test_workflow_performance_metrics(self, performance_services):
        """Test workflow performance measurement."""
        import time
        
        document_service = performance_services['document']
        ai_service = performance_services['ai']
        
        # Create test document
        content = "Performance test document. " * 100  # Medium-sized document
        file_data = BytesIO(content.encode())
        
        # Measure document processing time
        start_time = time.time()
        processed_doc = document_service.process_document(file_data, "performance_test.txt")
        processing_time = time.time() - start_time
        
        assert processed_doc is not None
        assert processing_time < 5.0  # Should process quickly
        
        # Measure AI processing time
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            
            def mock_ai_processing(*args, **kwargs):
                time.sleep(0.1)  # Simulate AI processing delay
                return "Performance test summary."
            
            mock_chain.run.side_effect = mock_ai_processing
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            start_time = time.time()
            summary = ai_service.generate_summary(processed_doc)
            ai_processing_time = time.time() - start_time
            
            assert summary is not None
            assert ai_processing_time >= 0.1  # Should include our simulated delay
            assert ai_processing_time < 1.0   # But not too slow
    
    def test_memory_usage_workflow(self, performance_services):
        """Test memory usage during workflow processing."""
        import gc
        import sys
        
        document_service = performance_services['document']
        ai_service = performance_services['ai']
        
        # Get initial memory usage
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # Process multiple documents
        for i in range(5):
            content = f"Memory test document {i}. " * 50
            file_data = BytesIO(content.encode())
            
            processed_doc = document_service.process_document(file_data, f"memory_test_{i}.txt")
            
            # Mock AI processing
            with patch.object(ai_service, 'langchain_manager') as mock_langchain:
                mock_chain = Mock()
                mock_chain.run.return_value = f"Summary for document {i}."
                mock_langchain.create_custom_chain.return_value = mock_chain
                
                summary = ai_service.generate_summary(processed_doc)
                assert summary is not None
        
        # Check memory usage after processing
        gc.collect()
        final_objects = len(gc.get_objects())
        
        # Memory usage should not grow excessively
        object_growth = final_objects - initial_objects
        assert object_growth < 1000, f"Memory usage grew by {object_growth} objects"
    
    def test_batch_processing_workflow(self, performance_services):
        """Test batch processing of multiple documents."""
        document_service = performance_services['document']
        ai_service = performance_services['ai']
        
        # Create batch of documents
        documents = []
        for i in range(3):
            content = f"Batch document {i}: This document contains information about topic {i}. " * 20
            file_data = BytesIO(content.encode())
            
            processed_doc = document_service.process_document(file_data, f"batch_doc_{i}.txt")
            documents.append(processed_doc)
        
        assert len(documents) == 3
        
        # Process all documents with AI
        summaries = []
        with patch.object(ai_service, 'langchain_manager') as mock_langchain:
            mock_chain = Mock()
            mock_chain.run.side_effect = [
                f"Summary for batch document {i}." for i in range(3)
            ]
            mock_langchain.create_custom_chain.return_value = mock_chain
            
            for i, doc in enumerate(documents):
                summary = ai_service.generate_summary(doc)
                summaries.append(summary)
                assert f"document {i}" in summary.summary.lower()
        
        assert len(summaries) == 3
        
        # Verify each document was processed correctly
        for i, (doc, summary) in enumerate(zip(documents, summaries)):
            assert doc.filename == f"batch_doc_{i}.txt"
            assert f"topic {i}" in doc.content
            assert summary.summary is not None


if __name__ == "__main__":
    pytest.main([__file__])