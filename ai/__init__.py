"""
AI processing package for document analysis and processing.
"""

from .bedrock_integration import BedrockManager, BedrockConfig, bedrock_manager

__all__ = [
    'BedrockManager',
    'BedrockConfig', 
    'bedrock_manager'
]