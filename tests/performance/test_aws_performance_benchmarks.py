"""
Performance tests and benchmarks for the AWS document processing application.
"""
import pytest
import time
import tempfile
import os
from io import BytesIO
from unittest.mock import Mock, patch
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from services.document_service import DocumentService
from services.ai_service import AWSAIService, SummaryOptions, QAOptions, ExtractionOptions
from services.aws_idp_service import AWSIntelligentDocumentProcessing
from models.document_models import ProcessedDocument
from utils.performance_monitor import PerformanceMonitor, performance_monitor
from utils.session_optimizer import SessionStateOptimizer, session_optimizer
from datetime import datetime


class TestAWSPerformanceMonitor:
    """Test performance monitoring functionality for AWS services."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.monitor = PerformanceMonitor(max_metrics=100)
    
    def teardown_method(self):
        """Clean up test fixtures."""
        self.monitor.clear_metrics()
    
    def test_performance_monitor_initialization(self):
        """Test performance monitor initialization."""
        assert self.monitor.max_metrics == 100
        assert len(self.monitor.metrics) == 0
    
    def test_operation_timing(self):
        """Test operation timing functionality."""
        @self.monitor.time_operation("test_operation")
        def test_function():
            time.sleep(0.1)  # Simulate work
            return "result"
        
        result = test_function()
        assert result == "result"
        
        report = self.monitor.get_performance_report()
        assert "test_operation" in report
        assert report["test_operation"]["count"] == 1
        assert report["test_operation"]["avg_time"] >= 0.1
    
    def test_concurrent_timing(self):
        """Test timing with concurrent operations."""
        @self.monitor.time_operation("concurrent_op")
        def concurrent_function(delay):
            time.sleep(delay)
            return f"result_{delay}"
        
        # Run multiple operations concurrently
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [
                executor.submit(concurrent_function, 0.05),
                executor.submit(concurrent_function, 0.1),
                executor.submit(concurrent_function, 0.15)
            ]
            
            for future in as_completed(futures):
                result = future.result()
                assert result.startswith("result_")
        
        report = self.monitor.get_performance_report()
        assert report["concurrent_op"]["count"] == 3
    
    def test_memory_tracking(self):
        """Test memory usage tracking."""
        initial_report = self.monitor.get_performance_report()
        
        # Create some data to use memory
        data = "x" * 1000000  # 1MB string
        
        @self.monitor.time_operation("memory_test")
        def memory_function():
            return len(data)
        
        result = memory_function()
        assert result == 1000000
        
        report = self.monitor.get_performance_report()
        assert "memory_test" in report


class TestAWSServicePerformance:
    """Test performance of AWS AI services."""
    
    @pytest.fixture
    def sample_document(self):
        """Create a sample document for performance testing."""
        return ProcessedDocument(
            filename="performance_test.txt",
            file_type=".txt",
            content="This is a performance test document. " * 100,  # Larger content
            metadata={"test": "performance"},
            word_count=600,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
    
    @pytest.fixture
    def aws_ai_service(self):
        """Create AWS AI service for performance testing."""
        return AWSAIService()
    
    @patch('services.ai_service.BedrockManager')
    def test_summarization_performance(self, mock_bedrock, aws_ai_service, sample_document):
        """Test summarization performance."""
        # Mock Bedrock for consistent timing
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Performance test summary"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        # Test multiple summarizations
        times = []
        for i in range(5):
            start_time = time.time()
            result = aws_ai_service.generate_summary(sample_document)
            end_time = time.time()
            
            times.append(end_time - start_time)
            assert result is not None
            assert result.processing_time > 0
        
        # Calculate performance metrics
        avg_time = sum(times) / len(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"Summarization Performance:")
        print(f"  Average time: {avg_time:.3f}s")
        print(f"  Min time: {min_time:.3f}s")
        print(f"  Max time: {max_time:.3f}s")
        
        # Performance assertions (adjust based on expected performance)
        assert avg_time < 5.0  # Should complete within 5 seconds
        assert max_time < 10.0  # Max time should be reasonable
    
    @patch('services.ai_service.BedrockManager')
    def test_qa_performance(self, mock_bedrock, aws_ai_service, sample_document):
        """Test Q&A performance."""
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.answer_question.return_value = "Performance test answer"
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        questions = [
            "What is this document about?",
            "What are the key points?",
            "What is the main topic?",
            "Who is the target audience?",
            "What are the conclusions?"
        ]
        
        times = []
        for question in questions:
            start_time = time.time()
            result = aws_ai_service.answer_question(sample_document, question)
            end_time = time.time()
            
            times.append(end_time - start_time)
            assert result is not None
            assert result.processing_time > 0
        
        avg_time = sum(times) / len(times)
        print(f"Q&A Performance (avg over {len(questions)} questions): {avg_time:.3f}s")
        
        assert avg_time < 3.0  # Should complete within 3 seconds on average
    
    @patch('services.ai_service.ComprehendService')
    @patch('services.ai_service.BedrockManager')
    def test_extraction_performance(self, mock_bedrock, mock_comprehend, aws_ai_service, sample_document):
        """Test data extraction performance."""
        # Mock services
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.extract_entities.return_value = '{"test": ["entity"]}'
        aws_ai_service.bedrock_manager = mock_bedrock_instance
        
        mock_comprehend_instance = Mock()
        mock_comprehend_result = Mock()
        mock_comprehend_result.data = {"entities": ["test"], "sentiment": "POSITIVE"}
        mock_comprehend_instance.detect_entities.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_sentiment.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_key_phrases.return_value = mock_comprehend_result
        aws_ai_service.comprehend_service = mock_comprehend_instance
        
        # Test extraction performance
        times = []
        for i in range(3):
            start_time = time.time()
            result = aws_ai_service.extract_data(sample_document)
            end_time = time.time()
            
            times.append(end_time - start_time)
            assert result is not None
            assert len(result.services_used) > 0
        
        avg_time = sum(times) / len(times)
        print(f"Data Extraction Performance: {avg_time:.3f}s")
        
        assert avg_time < 5.0  # Should complete within 5 seconds


class TestAWSIDPPerformance:
    """Test performance of AWS IDP service."""
    
    @pytest.fixture
    def aws_idp_service(self):
        """Create AWS IDP service for testing."""
        return AWSIntelligentDocumentProcessing()
    
    def test_service_status_performance(self, aws_idp_service):
        """Test performance of service status checks."""
        times = []
        
        for i in range(5):
            start_time = time.time()
            status = aws_idp_service.get_service_status()
            end_time = time.time()
            
            times.append(end_time - start_time)
            assert isinstance(status, dict)
        
        avg_time = sum(times) / len(times)
        print(f"Service Status Check Performance: {avg_time:.3f}s")
        
        assert avg_time < 2.0  # Should be fast
    
    def test_service_testing_performance(self, aws_idp_service):
        """Test performance of service connectivity tests."""
        start_time = time.time()
        test_results = aws_idp_service.test_all_services()
        end_time = time.time()
        
        test_time = end_time - start_time
        print(f"Service Testing Performance: {test_time:.3f}s")
        
        assert isinstance(test_results, dict)
        assert test_time < 10.0  # Should complete within 10 seconds


class TestConcurrentPerformance:
    """Test performance under concurrent load."""
    
    @pytest.fixture
    def large_document(self):
        """Create a larger document for stress testing."""
        content = "This is a stress test document. " * 1000  # Much larger content
        return ProcessedDocument(
            filename="stress_test.txt",
            file_type=".txt",
            content=content,
            metadata={"test": "stress"},
            word_count=6000,
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
    
    @patch('services.ai_service.BedrockManager')
    def test_concurrent_summarizations(self, mock_bedrock, large_document):
        """Test concurrent summarization performance."""
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Concurrent test summary"
        
        ai_service = AWSAIService()
        ai_service.bedrock_manager = mock_bedrock_instance
        
        def summarize_task():
            return ai_service.generate_summary(large_document)
        
        # Run multiple summarizations concurrently
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(summarize_task) for _ in range(5)]
            results = [future.result() for future in as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"Concurrent Summarization Performance: {total_time:.3f}s for 5 tasks")
        
        # All tasks should complete successfully
        assert len(results) == 5
        for result in results:
            assert result is not None
            assert result.processing_time > 0
        
        # Should be faster than sequential processing
        assert total_time < 15.0  # Reasonable time for concurrent processing
    
    @patch('services.ai_service.BedrockManager')
    def test_mixed_concurrent_operations(self, mock_bedrock, large_document):
        """Test mixed concurrent AI operations."""
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = "Mixed test summary"
        mock_bedrock_instance.answer_question.return_value = "Mixed test answer"
        
        ai_service = AWSAIService()
        ai_service.bedrock_manager = mock_bedrock_instance
        
        def summary_task():
            return ai_service.generate_summary(large_document)
        
        def qa_task():
            return ai_service.answer_question(large_document, "What is this about?")
        
        # Mix of different operations
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            futures.extend([executor.submit(summary_task) for _ in range(3)])
            futures.extend([executor.submit(qa_task) for _ in range(3)])
            
            results = [future.result() for future in as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"Mixed Concurrent Operations Performance: {total_time:.3f}s for 6 tasks")
        
        assert len(results) == 6
        assert total_time < 20.0


class TestMemoryPerformance:
    """Test memory usage and performance."""
    
    def test_memory_usage_with_large_documents(self):
        """Test memory usage with large documents."""
        # Create progressively larger documents
        document_sizes = [1000, 5000, 10000, 50000]  # Word counts
        
        for size in document_sizes:
            content = "word " * size
            doc = ProcessedDocument(
                filename=f"memory_test_{size}.txt",
                file_type=".txt",
                content=content,
                metadata={"size": size},
                word_count=size,
                page_count=1,
                upload_timestamp=datetime.now(),
                processing_status="completed"
            )
            
            # Test that document can be created and accessed
            assert doc.word_count == size
            assert len(doc.content.split()) == size
            
            print(f"Document with {size} words: {len(doc.content)} characters")
    
    def test_session_optimizer_performance(self):
        """Test session optimizer performance."""
        optimizer = SessionStateOptimizer(max_cache_size=100, cleanup_interval=60)
        
        # Add multiple items to cache
        start_time = time.time()
        
        for i in range(50):
            key = f"test_key_{i}"
            value = f"test_value_{i}" * 100  # Larger values
            optimizer.optimize_session_data(key, value)
        
        end_time = time.time()
        optimization_time = end_time - start_time
        
        print(f"Session Optimization Performance: {optimization_time:.3f}s for 50 items")
        
        assert optimization_time < 1.0  # Should be fast


class TestRealWorldPerformance:
    """Test performance with realistic scenarios."""
    
    @pytest.fixture
    def realistic_document(self):
        """Create a realistic business document."""
        content = """
        QUARTERLY BUSINESS REPORT - Q3 2024
        
        Executive Summary:
        Our company has shown significant growth in Q3 2024, with revenue increasing by 25% 
        compared to the same quarter last year. The technology division performed exceptionally 
        well, contributing 40% of total revenue.
        
        Financial Performance:
        - Total Revenue: $2.5 million (up 25% YoY)
        - Net Profit: $450,000 (up 30% YoY)
        - Operating Expenses: $2.05 million
        - Technology Division Revenue: $1 million
        - Marketing Division Revenue: $800,000
        - Sales Division Revenue: $700,000
        
        Key Achievements:
        1. Launched 3 new products in the AI/ML space
        2. Acquired 150 new enterprise customers
        3. Expanded team by 25 employees
        4. Opened new office in Seattle
        5. Achieved 99.9% uptime for cloud services
        
        Challenges:
        - Supply chain disruptions affected delivery times
        - Increased competition in the AI market
        - Higher employee acquisition costs
        - Cybersecurity threats requiring additional investment
        
        Future Outlook:
        We expect continued growth in Q4 2024, with projected revenue of $3 million.
        The company plans to invest heavily in R&D and expand internationally.
        
        Recommendations:
        1. Increase investment in cybersecurity by $200,000
        2. Hire 10 additional software engineers
        3. Expand marketing budget by 15%
        4. Consider strategic partnerships in Europe
        5. Implement new customer retention programs
        """
        
        return ProcessedDocument(
            filename="quarterly_report_q3_2024.txt",
            file_type=".txt",
            content=content,
            metadata={"type": "business_report", "quarter": "Q3_2024"},
            word_count=len(content.split()),
            page_count=1,
            upload_timestamp=datetime.now(),
            processing_status="completed"
        )
    
    @patch('services.ai_service.BedrockManager')
    @patch('services.ai_service.ComprehendService')
    def test_realistic_document_processing(self, mock_comprehend, mock_bedrock, realistic_document):
        """Test processing a realistic business document."""
        # Mock services with realistic responses
        mock_bedrock_instance = Mock()
        mock_bedrock_instance.summarize_document.return_value = (
            "Q3 2024 showed 25% revenue growth to $2.5M with strong technology division "
            "performance. Key achievements include new product launches and team expansion."
        )
        mock_bedrock_instance.answer_question.return_value = "Revenue increased by 25% to $2.5 million"
        mock_bedrock_instance.extract_entities.return_value = (
            '{"amounts": ["$2.5 million", "$450,000"], "percentages": ["25%", "30%"], '
            '"companies": ["company"], "locations": ["Seattle"]}'
        )
        
        mock_comprehend_instance = Mock()
        mock_comprehend_result = Mock()
        mock_comprehend_result.data = {
            "sentiment": "POSITIVE",
            "entities_by_type": {
                "QUANTITY": [{"text": "$2.5 million", "score": 0.95}]
            },
            "top_phrases": ["revenue growth", "technology division", "new products"]
        }
        mock_comprehend_instance.detect_sentiment.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_entities.return_value = mock_comprehend_result
        mock_comprehend_instance.detect_key_phrases.return_value = mock_comprehend_result
        
        ai_service = AWSAIService()
        ai_service.bedrock_manager = mock_bedrock_instance
        ai_service.comprehend_service = mock_comprehend_instance
        
        # Full processing pipeline
        start_time = time.time()
        
        # Generate summary
        summary_result = ai_service.generate_summary(realistic_document)
        
        # Answer business questions
        questions = [
            "What was the revenue growth?",
            "Which division performed best?",
            "What are the main challenges?",
            "What are the recommendations?"
        ]
        
        qa_results = []
        for question in questions:
            qa_result = ai_service.answer_question(realistic_document, question)
            qa_results.append(qa_result)
        
        # Extract financial data
        extraction_result = ai_service.extract_data(realistic_document)
        
        end_time = time.time()
        total_time = end_time - start_time
        
        print(f"Realistic Document Processing Performance:")
        print(f"  Total time: {total_time:.3f}s")
        print(f"  Summary time: {summary_result.processing_time:.3f}s")
        print(f"  Average Q&A time: {sum(qa.processing_time for qa in qa_results) / len(qa_results):.3f}s")
        print(f"  Extraction time: {extraction_result.processing_time:.3f}s")
        
        # Verify all operations completed successfully
        assert summary_result is not None
        assert len(qa_results) == 4
        assert extraction_result is not None
        
        # Performance assertions
        assert total_time < 30.0  # Complete processing should finish within 30 seconds
        assert summary_result.processing_time < 10.0
        assert extraction_result.processing_time < 10.0


class TestPerformanceRegression:
    """Test for performance regressions."""
    
    def test_performance_baseline(self):
        """Establish performance baseline for AWS services."""
        # This test serves as a baseline for future performance comparisons
        ai_service = AWSAIService()
        
        # Test basic operations timing
        start_time = time.time()
        status = ai_service.get_service_status()
        status_time = time.time() - start_time
        
        start_time = time.time()
        connection_result = ai_service.test_connection()
        connection_time = time.time() - start_time
        
        print(f"Performance Baseline:")
        print(f"  Service status check: {status_time:.3f}s")
        print(f"  Connection test: {connection_time:.3f}s")
        
        # Record baseline metrics (these can be compared in future runs)
        baseline_metrics = {
            "service_status_time": status_time,
            "connection_test_time": connection_time,
            "timestamp": datetime.now().isoformat()
        }
        
        # Basic performance assertions
        assert status_time < 5.0
        assert connection_time < 10.0
        
        return baseline_metrics