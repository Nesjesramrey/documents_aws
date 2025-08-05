"""Core data models for document processing."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class ProcessedDocument:
    """Represents a processed document with extracted content and metadata."""
    
    filename: str
    file_type: str
    content: str
    metadata: Dict[str, Any]
    word_count: int
    page_count: Optional[int]
    upload_timestamp: datetime
    processing_status: str
    
    def __post_init__(self):
        """Validate the processed document data."""
        if not self.filename:
            raise ValueError("Filename cannot be empty")
        if not self.content:
            raise ValueError("Content cannot be empty")
        if self.word_count < 0:
            raise ValueError("Word count cannot be negative")


@dataclass
class AIResult:
    """Represents the result of an AI processing operation."""
    
    result_type: str  # 'summary', 'qa', 'extraction'
    content: str
    confidence: Optional[float]
    processing_time: float
    timestamp: datetime
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        """Validate the AI result data."""
        valid_types = ['summary', 'qa', 'extraction']
        if self.result_type not in valid_types:
            raise ValueError(f"Result type must be one of {valid_types}")
        if self.confidence is not None and not (0.0 <= self.confidence <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.processing_time < 0:
            raise ValueError("Processing time cannot be negative")


@dataclass
class ExtractedEntity:
    """Represents an extracted entity from document content."""
    
    entity_type: str
    value: str
    confidence: float
    start_position: int
    end_position: int
    
    def __post_init__(self):
        """Validate the extracted entity data."""
        if not self.entity_type:
            raise ValueError("Entity type cannot be empty")
        if not self.value:
            raise ValueError("Entity value cannot be empty")
        if not (0.0 <= self.confidence <= 1.0):
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.start_position < 0:
            raise ValueError("Start position cannot be negative")
        if self.end_position < self.start_position:
            raise ValueError("End position must be greater than or equal to start position")