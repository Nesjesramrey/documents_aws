"""
Application configuration settings.
"""
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Settings:
    """Application settings configuration."""
    
    # File upload settings
    MAX_FILE_SIZE_MB: int = 10
    SUPPORTED_FORMATS: List[str] = field(default_factory=lambda: ['.pdf', '.docx', '.txt'])
    UPLOAD_DIR: str = 'uploads'
    
    # AI model settings (AWS-only)
    DEFAULT_MODEL: str = 'anthropic.claude-3-sonnet-20240229-v1:0'  # AWS Bedrock model
    MAX_SUMMARY_LENGTH: int = 500
    MAX_TOKENS: int = 4000
    TEMPERATURE: float = 0.7
    
    # Processing settings
    MAX_CONTENT_LENGTH: int = 100000  # Maximum characters to process
    CHUNK_SIZE: int = 1000  # For large document processing
    CHUNK_OVERLAP: int = 200
    
    # Caching settings
    CACHE_ENABLED: bool = True
    CACHE_TTL: int = 3600  # 1 hour
    CACHE_DIR: str = 'cache'
    
    # Logging settings
    LOG_LEVEL: str = 'INFO'
    LOG_DIR: str = 'logs'
    
    # API settings (AWS-only)
    API_TIMEOUT: int = 30
    MAX_RETRIES: int = 3
    
    # AWS settings
    AWS_ACCESS_KEY_ID: str = ''
    AWS_SECRET_ACCESS_KEY: str = ''
    AWS_REGION: str = 'us-east-1'
    AWS_S3_BUCKET: str = ''
    
    # AWS IDP settings (enabled by default since we're AWS-only)
    USE_AWS_TEXTRACT: bool = True
    USE_AWS_BEDROCK: bool = True
    USE_AWS_COMPREHEND: bool = True
    AWS_BEDROCK_MODEL_ID: str = 'anthropic.claude-3-sonnet-20240229-v1:0'
    AWS_TEXTRACT_FEATURES: List[str] = field(default_factory=lambda: ['TABLES', 'FORMS'])
    
    # UI settings
    PAGE_TITLE: str = 'Document Processing App'
    PAGE_ICON: str = '📄'
    LAYOUT: str = 'wide'
    
    # Performance settings
    MAX_CONCURRENT_REQUESTS: int = 5
    REQUEST_TIMEOUT: int = 300  # 5 minutes
    
    # Deployment settings
    ENVIRONMENT: str = 'development'
    DEBUG_MODE: bool = False
    
    # Streamlit server settings
    STREAMLIT_SERVER_PORT: int = 8501
    STREAMLIT_SERVER_ADDRESS: str = '0.0.0.0'
    STREAMLIT_SERVER_HEADLESS: bool = True
    STREAMLIT_BROWSER_GATHER_USAGE_STATS: bool = False
    
    def __post_init__(self):
        """Validate settings after initialization."""
        self.validate()
        self.create_directories()
    
    def validate(self) -> None:
        """Validate configuration settings."""
        if self.MAX_FILE_SIZE_MB <= 0:
            raise ValueError("MAX_FILE_SIZE_MB must be positive")
        
        if not self.SUPPORTED_FORMATS:
            raise ValueError("SUPPORTED_FORMATS cannot be empty")
        
        if self.MAX_SUMMARY_LENGTH <= 0:
            raise ValueError("MAX_SUMMARY_LENGTH must be positive")
        
        if not (0.0 <= self.TEMPERATURE <= 2.0):
            raise ValueError("TEMPERATURE must be between 0.0 and 2.0")
        
        if self.CACHE_TTL <= 0:
            raise ValueError("CACHE_TTL must be positive")
        
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.LOG_LEVEL.upper() not in valid_log_levels:
            raise ValueError(f"LOG_LEVEL must be one of {valid_log_levels}")
        
        if self.API_TIMEOUT <= 0:
            raise ValueError("API_TIMEOUT must be positive")
        
        if self.MAX_RETRIES < 0:
            raise ValueError("MAX_RETRIES cannot be negative")
    
    def create_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            self.UPLOAD_DIR,
            self.CACHE_DIR,
            self.LOG_DIR
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def load_from_env(cls) -> 'Settings':
        """Load settings from environment variables."""
        supported_formats = os.getenv('SUPPORTED_FORMATS', '.pdf,.docx,.txt')
        formats_list = [fmt.strip() for fmt in supported_formats.split(',') if fmt.strip()]
        
        return cls(
            # File upload settings
            MAX_FILE_SIZE_MB=int(os.getenv('MAX_FILE_SIZE_MB', '10')),
            SUPPORTED_FORMATS=formats_list,
            UPLOAD_DIR=os.getenv('UPLOAD_DIR', 'uploads'),
            
            # AI model settings (AWS-only)
            DEFAULT_MODEL=os.getenv('DEFAULT_MODEL', 'anthropic.claude-3-sonnet-20240229-v1:0'),
            MAX_SUMMARY_LENGTH=int(os.getenv('MAX_SUMMARY_LENGTH', '500')),
            MAX_TOKENS=int(os.getenv('MAX_TOKENS', '4000')),
            TEMPERATURE=float(os.getenv('TEMPERATURE', '0.7')),
            
            # Processing settings
            MAX_CONTENT_LENGTH=int(os.getenv('MAX_CONTENT_LENGTH', '100000')),
            CHUNK_SIZE=int(os.getenv('CHUNK_SIZE', '1000')),
            CHUNK_OVERLAP=int(os.getenv('CHUNK_OVERLAP', '200')),
            
            # Caching settings
            CACHE_ENABLED=os.getenv('CACHE_ENABLED', 'True').lower() == 'true',
            CACHE_TTL=int(os.getenv('CACHE_TTL', '3600')),
            CACHE_DIR=os.getenv('CACHE_DIR', 'cache'),
            
            # Logging settings
            LOG_LEVEL=os.getenv('LOG_LEVEL', 'INFO').upper(),
            LOG_DIR=os.getenv('LOG_DIR', 'logs'),
            
            # API settings (AWS-only)
            API_TIMEOUT=int(os.getenv('API_TIMEOUT', '30')),
            MAX_RETRIES=int(os.getenv('MAX_RETRIES', '3')),
            
            # AWS settings
            AWS_ACCESS_KEY_ID=os.getenv('AWS_ACCESS_KEY_ID', ''),
            AWS_SECRET_ACCESS_KEY=os.getenv('AWS_SECRET_ACCESS_KEY', ''),
            AWS_REGION=os.getenv('AWS_REGION', 'us-east-1'),
            AWS_S3_BUCKET=os.getenv('AWS_S3_BUCKET', ''),
            
            # AWS IDP settings (enabled by default since we're AWS-only)
            USE_AWS_TEXTRACT=os.getenv('USE_AWS_TEXTRACT', 'True').lower() == 'true',
            USE_AWS_BEDROCK=os.getenv('USE_AWS_BEDROCK', 'True').lower() == 'true',
            USE_AWS_COMPREHEND=os.getenv('USE_AWS_COMPREHEND', 'True').lower() == 'true',
            AWS_BEDROCK_MODEL_ID=os.getenv('AWS_BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0'),
            AWS_TEXTRACT_FEATURES=os.getenv('AWS_TEXTRACT_FEATURES', 'TABLES,FORMS').split(','),
            
            # UI settings
            PAGE_TITLE=os.getenv('PAGE_TITLE', 'Document Processing App'),
            PAGE_ICON=os.getenv('PAGE_ICON', '📄'),
            LAYOUT=os.getenv('LAYOUT', 'wide'),
            
            # Performance settings
            MAX_CONCURRENT_REQUESTS=int(os.getenv('MAX_CONCURRENT_REQUESTS', '5')),
            REQUEST_TIMEOUT=int(os.getenv('REQUEST_TIMEOUT', '300')),
            
            # Deployment settings
            ENVIRONMENT=os.getenv('ENVIRONMENT', 'development'),
            DEBUG_MODE=os.getenv('DEBUG_MODE', 'False').lower() == 'true',
            
            # Streamlit server settings
            STREAMLIT_SERVER_PORT=int(os.getenv('STREAMLIT_SERVER_PORT', '8501')),
            STREAMLIT_SERVER_ADDRESS=os.getenv('STREAMLIT_SERVER_ADDRESS', '0.0.0.0'),
            STREAMLIT_SERVER_HEADLESS=os.getenv('STREAMLIT_SERVER_HEADLESS', 'True').lower() == 'true',
            STREAMLIT_BROWSER_GATHER_USAGE_STATS=os.getenv('STREAMLIT_BROWSER_GATHER_USAGE_STATS', 'False').lower() == 'true'
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert settings to dictionary."""
        return {
            field.name: getattr(self, field.name)
            for field in self.__dataclass_fields__.values()
        }
    
    def get_file_size_bytes(self) -> int:
        """Get maximum file size in bytes."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024
    
    def is_supported_format(self, filename: str) -> bool:
        """Check if file format is supported."""
        file_ext = Path(filename).suffix.lower()
        return file_ext in [fmt.lower() for fmt in self.SUPPORTED_FORMATS]


# Global settings instance
settings = Settings.load_from_env()