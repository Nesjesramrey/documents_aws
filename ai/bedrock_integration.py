"""
Amazon Bedrock integration module for LLM-powered document processing.
"""
import json
import logging
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger


logger = get_logger(__name__)


@dataclass
class BedrockConfig:
    """Configuration for Bedrock LLM initialization."""
    model_id: str
    max_tokens: int = 4000
    temperature: float = 0.7
    top_p: float = 0.9
    region: str = 'us-east-1'
    api_timeout: int = 30
    max_retries: int = 3


class BedrockManager:
    """Manager class for Amazon Bedrock LLM operations."""
    
    def __init__(self, config: Optional[BedrockConfig] = None):
        """
        Initialize Bedrock manager.
        
        Args:
            config: Bedrock configuration. If None, uses default settings.
        """
        self.config = config or self._get_default_config()
        self.error_handler = ErrorHandler()
        self._bedrock_client = None
        
        logger.info(f"BedrockManager initialized with model: {self.config.model_id}")
    
    def _get_default_config(self) -> BedrockConfig:
        """Get default Bedrock configuration from settings."""
        return BedrockConfig(
            model_id=settings.AWS_BEDROCK_MODEL_ID,
            max_tokens=settings.MAX_TOKENS,
            temperature=settings.TEMPERATURE,
            region=settings.AWS_REGION,
            api_timeout=settings.API_TIMEOUT,
            max_retries=settings.MAX_RETRIES
        )
    
    @property
    def bedrock_client(self):
        """Lazy initialization of Bedrock client."""
        if self._bedrock_client is None:
            try:
                self._bedrock_client = boto3.client(
                    'bedrock-runtime',
                    region_name=self.config.region,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
                )
                logger.info(f"Bedrock client initialized for region: {self.config.region}")
            except Exception as e:
                error_msg = f"Failed to initialize Bedrock client: {str(e)}"
                logger.error(error_msg)
                raise Exception(error_msg) from e
        
        return self._bedrock_client
    
    def invoke_model(
        self, 
        prompt: str, 
        model_id: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> str:
        """
        Invoke Bedrock model with given prompt.
        
        Args:
            prompt: Input prompt for the model.
            model_id: Optional model ID override.
            max_tokens: Optional max tokens override.
            temperature: Optional temperature override.
            
        Returns:
            Model response text.
            
        Raises:
            Exception: If model invocation fails.
        """
        try:
            model = model_id or self.config.model_id
            max_tok = max_tokens or self.config.max_tokens
            temp = temperature or self.config.temperature
            
            logger.debug(f"Invoking Bedrock model: {model}")
            
            # Prepare request body based on model type
            request_body = self._prepare_request_body(prompt, model, max_tok, temp)
            
            # Invoke model
            response = self.bedrock_client.invoke_model(
                modelId=model,
                body=json.dumps(request_body),
                contentType='application/json',
                accept='application/json'
            )
            
            # Parse response
            response_body = json.loads(response['body'].read())
            result_text = self._parse_response(response_body, model)
            
            logger.debug(f"Model invocation successful. Response length: {len(result_text)}")
            return result_text
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Bedrock error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Bedrock model invocation failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def _prepare_request_body(
        self, 
        prompt: str, 
        model_id: str, 
        max_tokens: int, 
        temperature: float
    ) -> Dict[str, Any]:
        """Prepare request body based on model type."""
        
        if 'claude' in model_id.lower():
            # Claude model format
            return {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "temperature": temperature,
                "top_p": self.config.top_p,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }
        elif 'titan' in model_id.lower():
            # Amazon Titan model format
            return {
                "inputText": prompt,
                "textGenerationConfig": {
                    "maxTokenCount": max_tokens,
                    "temperature": temperature,
                    "topP": self.config.top_p
                }
            }
        elif 'jurassic' in model_id.lower():
            # AI21 Jurassic model format
            return {
                "prompt": prompt,
                "maxTokens": max_tokens,
                "temperature": temperature,
                "topP": self.config.top_p
            }
        elif 'command' in model_id.lower():
            # Cohere Command model format
            return {
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "p": self.config.top_p,
                "k": 0,
                "stop_sequences": [],
                "return_likelihoods": "NONE"
            }
        else:
            # Default format (try Claude format)
            logger.warning(f"Unknown model type: {model_id}, using Claude format")
            return {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "temperature": temperature,
                "top_p": self.config.top_p,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }
    
    def _parse_response(self, response_body: Dict[str, Any], model_id: str) -> str:
        """Parse response based on model type."""
        
        if 'claude' in model_id.lower():
            # Claude response format
            content = response_body.get('content', [])
            if content and isinstance(content, list):
                return content[0].get('text', '')
            return response_body.get('completion', '')
        
        elif 'titan' in model_id.lower():
            # Amazon Titan response format
            results = response_body.get('results', [])
            if results:
                return results[0].get('outputText', '')
            return ''
        
        elif 'jurassic' in model_id.lower():
            # AI21 Jurassic response format
            completions = response_body.get('completions', [])
            if completions:
                return completions[0].get('data', {}).get('text', '')
            return ''
        
        elif 'command' in model_id.lower():
            # Cohere Command response format
            generations = response_body.get('generations', [])
            if generations:
                return generations[0].get('text', '')
            return ''
        
        else:
            # Try common response fields
            return (response_body.get('completion') or 
                   response_body.get('text') or 
                   response_body.get('output') or 
                   str(response_body))
    
    def summarize_document(
        self, 
        content: str, 
        summary_type: str = "standard",
        max_length: int = 500
    ) -> str:
        """
        Generate document summary using Bedrock.
        
        Args:
            content: Document content to summarize.
            summary_type: Type of summary (standard, executive, bullet).
            max_length: Maximum summary length.
            
        Returns:
            Generated summary.
        """
        try:
            if summary_type == "executive":
                prompt = f"""Create an executive summary of the following document. 
Focus on key business insights, decisions, and actionable items.
Keep it concise and professional, approximately {max_length} words.

Document:
{content}

Executive Summary:"""
            
            elif summary_type == "bullet":
                prompt = f"""Summarize the following document in bullet points.
Extract the most important information and present it in a clear, organized list.
Use bullet points to highlight key facts, findings, and conclusions.

Document:
{content}

Key Points:
•"""
            
            else:  # standard
                prompt = f"""Please provide a comprehensive summary of the following document. 
Focus on the main points, key findings, and important details.
Keep the summary concise but informative, approximately {max_length} words.

Document:
{content}

Summary:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Document summarization failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def answer_question(
        self, 
        context: str, 
        question: str,
        include_confidence: bool = False
    ) -> str:
        """
        Answer question about document using Bedrock.
        
        Args:
            context: Document context.
            question: Question to answer.
            include_confidence: Whether to include confidence score.
            
        Returns:
            Answer to the question.
        """
        try:
            if include_confidence:
                prompt = f"""Based on the following document context, answer the question and provide a confidence score (0-100).
If the answer cannot be found in the document, state that clearly and give a confidence score of 0.

Context:
{context}

Question: {question}

Please provide your answer in the following format:
Answer: [Your answer here]
Confidence: [0-100]
Reasoning: [Brief explanation of your confidence level]"""
            else:
                prompt = f"""Based on the following document context, please answer the question as accurately as possible.
If the answer cannot be found in the document, please state that clearly.
Provide specific references to the document content when possible.

Context:
{context}

Question: {question}

Answer:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Question answering failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def extract_entities(self, content: str) -> str:
        """
        Extract entities from document using Bedrock.
        
        Args:
            content: Document content.
            
        Returns:
            Extracted entities in JSON format.
        """
        try:
            prompt = f"""Extract key entities from the following text. Identify and categorize the following types of entities:
- People (names, titles, roles)
- Organizations (companies, institutions)
- Locations (cities, countries, addresses)
- Dates (specific dates, time periods)
- Numbers (amounts, quantities, percentages)
- Products/Services
- Other relevant entities

Text:
{content}

Please format the output as JSON with the following structure:
{{
    "people": [],
    "organizations": [],
    "locations": [],
    "dates": [],
    "numbers": [],
    "products_services": [],
    "other": []
}}

Extracted Entities:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Entity extraction failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def extract_structured_data(self, content: str) -> str:
        """
        Extract structured data from document using Bedrock.
        
        Args:
            content: Document content.
            
        Returns:
            Structured data in JSON format.
        """
        try:
            prompt = f"""Extract structured data from the following document and format it as JSON.
Look for patterns like tables, lists, key-value pairs, and structured information.
Organize the data logically and maintain the relationships between different pieces of information.

Document:
{content}

Please extract and structure the data in a clear JSON format:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Structured data extraction failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def extract_financial_data(self, content: str) -> str:
        """
        Extract financial data from document using Bedrock.
        
        Args:
            content: Document content.
            
        Returns:
            Financial data in JSON format.
        """
        try:
            prompt = f"""Extract financial information from the following document.
Look for monetary amounts, financial metrics, dates, and related context.
Format the output as structured JSON.

Document:
{content}

Extract financial data in this format:
{{
    "amounts": [
        {{"value": "amount", "currency": "currency", "context": "description", "date": "date if available"}}
    ],
    "metrics": [
        {{"name": "metric name", "value": "value", "unit": "unit", "period": "time period"}}
    ],
    "financial_statements": {{
        "revenue": [],
        "expenses": [],
        "assets": [],
        "liabilities": []
    }}
}}

Financial Data:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Financial data extraction failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def analyze_sentiment(self, content: str) -> str:
        """
        Analyze sentiment of document using Bedrock.
        
        Args:
            content: Document content.
            
        Returns:
            Sentiment analysis result.
        """
        try:
            prompt = f"""Analyze the sentiment and tone of the following document.
Provide an overall sentiment score and identify key emotional indicators.

Document:
{content}

Please provide:
1. Overall Sentiment: (Positive/Negative/Neutral)
2. Confidence Score: (0-100)
3. Key Emotional Indicators: (list of phrases or words that indicate sentiment)
4. Tone Analysis: (formal/informal, professional/casual, etc.)

Analysis:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Sentiment analysis failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def classify_document(self, content: str) -> str:
        """
        Classify document topics using Bedrock.
        
        Args:
            content: Document content.
            
        Returns:
            Document classification result.
        """
        try:
            prompt = f"""Classify the main topics and themes in the following document.
Identify the primary subject matter and any secondary topics.

Document:
{content}

Please provide:
1. Primary Topic: (main subject)
2. Secondary Topics: (list of related subjects)
3. Keywords: (key terms and phrases)
4. Category: (business, legal, technical, academic, etc.)

Classification:"""
            
            return self.invoke_model(prompt)
            
        except Exception as e:
            error_msg = f"Document classification failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def list_available_models(self) -> List[str]:
        """
        List available Bedrock models.
        
        Returns:
            List of available model IDs.
        """
        try:
            # Use bedrock (not bedrock-runtime) client for listing models
            bedrock_client = boto3.client(
                'bedrock',
                region_name=self.config.region,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
            )
            
            response = bedrock_client.list_foundation_models()
            models = []
            
            for model in response.get('modelSummaries', []):
                models.append(model['modelId'])
            
            logger.info(f"Found {len(models)} available Bedrock models")
            return models
            
        except Exception as e:
            logger.error(f"Failed to list Bedrock models: {str(e)}")
            return []
    
    def test_connection(self) -> bool:
        """
        Test Bedrock connection.
        
        Returns:
            True if connection is successful, False otherwise.
        """
        try:
            # Make a simple test call
            test_prompt = "Hello, this is a test."
            response = self.invoke_model(test_prompt)
            
            if response and len(response) > 0:
                logger.info("Bedrock connection test successful")
                return True
            else:
                logger.error("Bedrock connection test failed: empty response")
                return False
                
        except Exception as e:
            logger.error(f"Bedrock connection test failed: {str(e)}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about current model configuration.
        
        Returns:
            Dictionary with model information.
        """
        return {
            "model_id": self.config.model_id,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "top_p": self.config.top_p,
            "region": self.config.region,
            "timeout": self.config.api_timeout,
            "max_retries": self.config.max_retries,
            "is_initialized": self._bedrock_client is not None
        }
    
    def update_config(self, **kwargs) -> None:
        """
        Update Bedrock configuration.
        
        Args:
            **kwargs: Configuration parameters to update.
        """
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                logger.info(f"Updated Bedrock config {key}: {value}")
        
        # Reset client to force reinitialization with new config
        self._bedrock_client = None
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self._bedrock_client = None
        logger.info("BedrockManager cleaned up")


# Global Bedrock manager instance
bedrock_manager = BedrockManager()