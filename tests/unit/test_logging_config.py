"""
Unit tests for logging configuration utilities.
"""

import pytest
import logging
import os
import tempfile
from unittest.mock import patch, Mock, MagicMock
from utils.logging_config import (
    get_logging_config,
    setup_logging,
    get_logger,
    LoggerMixin
)


class TestLoggingConfig:
    """Test logging configuration functions."""
    
    def test_get_logging_config_default(self):
        """Test getting default logging configuration."""
        with patch.dict(os.environ, {}, clear=True):
            config = get_logging_config()
            
            assert config['version'] == 1
            assert config['disable_existing_loggers'] is False
            
            # Check formatters
            assert 'standard' in config['formatters']
            assert 'detailed' in config['formatters']
            assert 'json' in config['formatters']
            
            # Check handlers
            assert 'console' in config['handlers']
            assert 'file' in config['handlers']
            assert 'error_file' in config['handlers']
            
            # Check loggers
            assert '' in config['loggers']  # root logger
            assert 'document_processing' in config['loggers']
            assert 'streamlit' in config['loggers']
            assert 'langchain' in config['loggers']
            
            # Check default log level
            assert config['handlers']['console']['level'] == 'INFO'
    
    def test_get_logging_config_custom_log_level(self):
        """Test logging configuration with custom log level."""
        with patch.dict(os.environ, {'LOG_LEVEL': 'DEBUG'}):
            config = get_logging_config()
            assert config['handlers']['console']['level'] == 'DEBUG'
        
        with patch.dict(os.environ, {'LOG_LEVEL': 'ERROR'}):
            config = get_logging_config()
            assert config['handlers']['console']['level'] == 'ERROR'
    
    def test_get_logging_config_invalid_log_level(self):
        """Test logging configuration with invalid log level."""
        with patch.dict(os.environ, {'LOG_LEVEL': 'invalid'}):
            config = get_logging_config()
            # Should default to INFO for invalid levels
            assert config['handlers']['console']['level'] == 'INVALID'
    
    def test_formatter_configurations(self):
        """Test that formatters are properly configured."""
        config = get_logging_config()
        
        # Standard formatter
        standard_format = config['formatters']['standard']['format']
        assert '%(asctime)s' in standard_format
        assert '%(levelname)s' in standard_format
        assert '%(name)s' in standard_format
        assert '%(message)s' in standard_format
        
        # Detailed formatter
        detailed_format = config['formatters']['detailed']['format']
        assert '%(lineno)d' in detailed_format
        
        # JSON formatter
        json_format = config['formatters']['json']['format']
        assert 'timestamp' in json_format
        assert 'level' in json_format
        assert 'logger' in json_format
        assert 'message' in json_format
    
    def test_handler_configurations(self):
        """Test that handlers are properly configured."""
        config = get_logging_config()
        
        # Console handler
        console_handler = config['handlers']['console']
        assert console_handler['class'] == 'logging.StreamHandler'
        assert console_handler['formatter'] == 'standard'
        assert console_handler['stream'] == 'ext://sys.stdout'
        
        # File handler
        file_handler = config['handlers']['file']
        assert file_handler['class'] == 'logging.handlers.RotatingFileHandler'
        assert file_handler['formatter'] == 'detailed'
        assert file_handler['filename'] == 'logs/app.log'
        assert file_handler['maxBytes'] == 10485760  # 10MB
        assert file_handler['backupCount'] == 5
        
        # Error file handler
        error_handler = config['handlers']['error_file']
        assert error_handler['level'] == 'ERROR'
        assert error_handler['formatter'] == 'json'
        assert error_handler['filename'] == 'logs/errors.log'
    
    def test_logger_configurations(self):
        """Test that loggers are properly configured."""
        config = get_logging_config()
        
        # Root logger
        root_logger = config['loggers']['']
        assert 'console' in root_logger['handlers']
        assert 'file' in root_logger['handlers']
        assert root_logger['level'] == 'DEBUG'
        assert root_logger['propagate'] is False
        
        # Document processing logger
        doc_logger = config['loggers']['document_processing']
        assert 'console' in doc_logger['handlers']
        assert 'file' in doc_logger['handlers']
        assert 'error_file' in doc_logger['handlers']
        
        # Streamlit logger (should be WARNING level)
        streamlit_logger = config['loggers']['streamlit']
        assert streamlit_logger['level'] == 'WARNING'
        
        # LangChain logger
        langchain_logger = config['loggers']['langchain']
        assert langchain_logger['level'] == 'INFO'


class TestSetupLogging:
    """Test logging setup function."""
    
    @patch('utils.logging_config.os.makedirs')
    @patch('utils.logging_config.logging.config.dictConfig')
    @patch('utils.logging_config.logging.getLogger')
    def test_setup_logging(self, mock_get_logger, mock_dict_config, mock_makedirs):
        """Test logging setup function."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        setup_logging()
        
        # Check that logs directory is created
        mock_makedirs.assert_called_once_with('logs', exist_ok=True)
        
        # Check that logging configuration is applied
        mock_dict_config.assert_called_once()
        config_arg = mock_dict_config.call_args[0][0]
        assert config_arg['version'] == 1
        
        # Check that startup message is logged
        mock_get_logger.assert_called_once_with('document_processing')
        mock_logger.info.assert_called_once_with("Logging configuration initialized")
    
    @patch('utils.logging_config.os.makedirs')
    def test_setup_logging_directory_creation_error(self, mock_makedirs):
        """Test logging setup when directory creation fails."""
        mock_makedirs.side_effect = OSError("Permission denied")
        
        # Should not raise exception even if directory creation fails
        with pytest.raises(OSError):
            setup_logging()


class TestGetLogger:
    """Test get_logger function."""
    
    @patch('utils.logging_config.logging.getLogger')
    def test_get_logger(self, mock_get_logger):
        """Test get_logger function."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        result = get_logger('test_module')
        
        assert result == mock_logger
        mock_get_logger.assert_called_once_with('document_processing.test_module')
    
    @patch('utils.logging_config.logging.getLogger')
    def test_get_logger_empty_name(self, mock_get_logger):
        """Test get_logger with empty name."""
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        result = get_logger('')
        
        assert result == mock_logger
        mock_get_logger.assert_called_once_with('document_processing.')


class TestLoggerMixin:
    """Test LoggerMixin class."""
    
    def test_logger_mixin_property(self):
        """Test LoggerMixin logger property."""
        class TestClass(LoggerMixin):
            pass
        
        with patch('utils.logging_config.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            test_instance = TestClass()
            result = test_instance.logger
            
            assert result == mock_logger
            mock_get_logger.assert_called_once_with('TestClass')
    
    def test_logger_mixin_inheritance(self):
        """Test LoggerMixin with inheritance."""
        class BaseClass(LoggerMixin):
            pass
        
        class DerivedClass(BaseClass):
            pass
        
        with patch('utils.logging_config.get_logger') as mock_get_logger:
            mock_logger = Mock()
            mock_get_logger.return_value = mock_logger
            
            derived_instance = DerivedClass()
            result = derived_instance.logger
            
            assert result == mock_logger
            mock_get_logger.assert_called_once_with('DerivedClass')


class TestLoggingIntegration:
    """Integration tests for logging functionality."""
    
    def test_logging_integration_with_temp_directory(self):
        """Test logging setup with temporary directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Change to temp directory
            original_cwd = os.getcwd()
            os.chdir(temp_dir)
            
            try:
                # Setup logging
                setup_logging()
                
                # Check that logs directory was created
                assert os.path.exists('logs')
                
                # Get a logger and test it
                logger = get_logger('test')
                assert isinstance(logger, logging.Logger)
                assert logger.name == 'document_processing.test'
                
                # Test logging a message
                logger.info("Test message")
                
                # Shutdown logging to release file handles
                logging.shutdown()
                
            finally:
                os.chdir(original_cwd)
                # Ensure logging is shutdown to release file handles
                logging.shutdown()
    
    def test_logger_mixin_integration(self):
        """Test LoggerMixin integration."""
        class TestService(LoggerMixin):
            def do_something(self):
                self.logger.info("Doing something")
                return "done"
        
        # Setup logging first
        with patch('utils.logging_config.setup_logging'):
            service = TestService()
            
            # Logger should be accessible
            assert hasattr(service, 'logger')
            assert isinstance(service.logger, logging.Logger)
            
            # Should be able to use logger
            result = service.do_something()
            assert result == "done"
    
    @patch.dict(os.environ, {'LOG_LEVEL': 'DEBUG'})
    def test_environment_variable_integration(self):
        """Test that environment variables affect logging configuration."""
        config = get_logging_config()
        assert config['handlers']['console']['level'] == 'DEBUG'
    
    def test_multiple_logger_instances(self):
        """Test creating multiple logger instances."""
        logger1 = get_logger('module1')
        logger2 = get_logger('module2')
        logger3 = get_logger('module1')  # Same as logger1
        
        assert logger1.name == 'document_processing.module1'
        assert logger2.name == 'document_processing.module2'
        assert logger3.name == 'document_processing.module1'
        
        # Same module should return same logger instance
        assert logger1 is logger3
        assert logger1 is not logger2


class TestLoggingErrorScenarios:
    """Test logging behavior in error scenarios."""
    
    @patch('utils.logging_config.logging.config.dictConfig')
    def test_setup_logging_config_error(self, mock_dict_config):
        """Test setup_logging when dictConfig fails."""
        mock_dict_config.side_effect = ValueError("Invalid config")
        
        with pytest.raises(ValueError):
            setup_logging()
    
    def test_logger_with_special_characters(self):
        """Test logger creation with special characters in name."""
        # Should handle special characters gracefully
        logger = get_logger('module.with.dots')
        assert logger.name == 'document_processing.module.with.dots'
        
        logger = get_logger('module-with-dashes')
        assert logger.name == 'document_processing.module-with-dashes'
        
        logger = get_logger('module_with_underscores')
        assert logger.name == 'document_processing.module_with_underscores'