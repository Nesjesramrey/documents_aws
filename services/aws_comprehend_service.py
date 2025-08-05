"""
Amazon Comprehend service for NLP analysis of documents.
"""
import json
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger


logger = get_logger(__name__)


@dataclass
class ComprehendAnalysisResult:
    """Result of Comprehend analysis."""
    analysis_type: str
    data: Dict[str, Any]
    confidence_score: Optional[float] = None
    processing_time: float = 0.0
    language_code: str = 'en'
    metadata: Dict[str, Any] = None


class ComprehendService:
    """Service for Amazon Comprehend NLP analysis."""
    
    def __init__(self):
        """Initialize Comprehend service."""
        self._comprehend_client = None
        self.error_handler = ErrorHandler()
        
        logger.info("ComprehendService initialized")
    
    @property
    def comprehend_client(self):
        """Lazy initialization of Comprehend client."""
        if self._comprehend_client is None:
            try:
                self._comprehend_client = boto3.client(
                    'comprehend',
                    region_name=settings.AWS_REGION,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
                )
                logger.info(f"Comprehend client initialized for region: {settings.AWS_REGION}")
            except Exception as e:
                error_msg = f"Failed to initialize Comprehend client: {str(e)}"
                logger.error(error_msg)
                raise Exception(error_msg) from e
        
        return self._comprehend_client
    
    def detect_sentiment(self, text: str, language_code: str = 'en') -> ComprehendAnalysisResult:
        """
        Detect sentiment in text using Amazon Comprehend.
        
        Args:
            text: Text to analyze.
            language_code: Language code (e.g., 'en', 'es').
            
        Returns:
            ComprehendAnalysisResult with sentiment data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting sentiment detection with Comprehend")
            
            # Truncate text if too long (Comprehend has limits)
            if len(text) > 5000:
                text = text[:5000]
                logger.warning("Text truncated to 5000 characters for sentiment analysis")
            
            response = self.comprehend_client.detect_sentiment(
                Text=text,
                LanguageCode=language_code
            )
            
            processing_time = time.time() - start_time
            
            # Extract sentiment data
            sentiment_data = {
                'sentiment': response.get('Sentiment', 'NEUTRAL'),
                'sentiment_score': response.get('SentimentScore', {}),
                'mixed_score': response.get('SentimentScore', {}).get('Mixed', 0),
                'negative_score': response.get('SentimentScore', {}).get('Negative', 0),
                'neutral_score': response.get('SentimentScore', {}).get('Neutral', 0),
                'positive_score': response.get('SentimentScore', {}).get('Positive', 0)
            }
            
            # Calculate overall confidence
            confidence = max(sentiment_data['sentiment_score'].values()) if sentiment_data['sentiment_score'] else 0
            
            result = ComprehendAnalysisResult(
                analysis_type='sentiment',
                data=sentiment_data,
                confidence_score=confidence,
                processing_time=processing_time,
                language_code=language_code,
                metadata={'text_length': len(text)}
            )
            
            logger.info(f"Sentiment detection completed in {processing_time:.2f}s. Sentiment: {sentiment_data['sentiment']}")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Comprehend sentiment error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Sentiment detection failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def detect_entities(self, text: str, language_code: str = 'en') -> ComprehendAnalysisResult:
        """
        Detect entities in text using Amazon Comprehend.
        
        Args:
            text: Text to analyze.
            language_code: Language code.
            
        Returns:
            ComprehendAnalysisResult with entities data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting entity detection with Comprehend")
            
            # Truncate text if too long
            if len(text) > 5000:
                text = text[:5000]
                logger.warning("Text truncated to 5000 characters for entity detection")
            
            response = self.comprehend_client.detect_entities(
                Text=text,
                LanguageCode=language_code
            )
            
            processing_time = time.time() - start_time
            
            # Process entities
            entities_by_type = {
                'PERSON': [],
                'LOCATION': [],
                'ORGANIZATION': [],
                'COMMERCIAL_ITEM': [],
                'EVENT': [],
                'DATE': [],
                'QUANTITY': [],
                'TITLE': [],
                'OTHER': []
            }
            
            total_confidence = 0
            entity_count = 0
            
            for entity in response.get('Entities', []):
                entity_type = entity.get('Type', 'OTHER')
                entity_text = entity.get('Text', '')
                entity_score = entity.get('Score', 0)
                
                entity_data = {
                    'text': entity_text,
                    'score': entity_score,
                    'begin_offset': entity.get('BeginOffset', 0),
                    'end_offset': entity.get('EndOffset', 0)
                }
                
                if entity_type in entities_by_type:
                    entities_by_type[entity_type].append(entity_data)
                else:
                    entities_by_type['OTHER'].append(entity_data)
                
                total_confidence += entity_score
                entity_count += 1
            
            # Calculate average confidence
            avg_confidence = total_confidence / entity_count if entity_count > 0 else 0
            
            entities_data = {
                'entities_by_type': entities_by_type,
                'total_entities': entity_count,
                'entity_types_found': [t for t, entities in entities_by_type.items() if entities]
            }
            
            result = ComprehendAnalysisResult(
                analysis_type='entities',
                data=entities_data,
                confidence_score=avg_confidence,
                processing_time=processing_time,
                language_code=language_code,
                metadata={'text_length': len(text), 'entity_count': entity_count}
            )
            
            logger.info(f"Entity detection completed in {processing_time:.2f}s. Found {entity_count} entities")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Comprehend entities error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Entity detection failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def detect_key_phrases(self, text: str, language_code: str = 'en') -> ComprehendAnalysisResult:
        """
        Detect key phrases in text using Amazon Comprehend.
        
        Args:
            text: Text to analyze.
            language_code: Language code.
            
        Returns:
            ComprehendAnalysisResult with key phrases data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting key phrase detection with Comprehend")
            
            # Truncate text if too long
            if len(text) > 5000:
                text = text[:5000]
                logger.warning("Text truncated to 5000 characters for key phrase detection")
            
            response = self.comprehend_client.detect_key_phrases(
                Text=text,
                LanguageCode=language_code
            )
            
            processing_time = time.time() - start_time
            
            # Process key phrases
            key_phrases = []
            total_confidence = 0
            
            for phrase in response.get('KeyPhrases', []):
                phrase_data = {
                    'text': phrase.get('Text', ''),
                    'score': phrase.get('Score', 0),
                    'begin_offset': phrase.get('BeginOffset', 0),
                    'end_offset': phrase.get('EndOffset', 0)
                }
                key_phrases.append(phrase_data)
                total_confidence += phrase_data['score']
            
            # Calculate average confidence
            avg_confidence = total_confidence / len(key_phrases) if key_phrases else 0
            
            # Sort by confidence score
            key_phrases.sort(key=lambda x: x['score'], reverse=True)
            
            phrases_data = {
                'key_phrases': key_phrases,
                'total_phrases': len(key_phrases),
                'top_phrases': [p['text'] for p in key_phrases[:10]]  # Top 10 phrases
            }
            
            result = ComprehendAnalysisResult(
                analysis_type='key_phrases',
                data=phrases_data,
                confidence_score=avg_confidence,
                processing_time=processing_time,
                language_code=language_code,
                metadata={'text_length': len(text), 'phrase_count': len(key_phrases)}
            )
            
            logger.info(f"Key phrase detection completed in {processing_time:.2f}s. Found {len(key_phrases)} phrases")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Comprehend key phrases error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Key phrase detection failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def detect_language(self, text: str) -> ComprehendAnalysisResult:
        """
        Detect dominant language in text using Amazon Comprehend.
        
        Args:
            text: Text to analyze.
            
        Returns:
            ComprehendAnalysisResult with language data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting language detection with Comprehend")
            
            # Use first 1000 characters for language detection
            sample_text = text[:1000] if len(text) > 1000 else text
            
            response = self.comprehend_client.detect_dominant_language(Text=sample_text)
            
            processing_time = time.time() - start_time
            
            # Process language data
            languages = response.get('Languages', [])
            
            language_data = {
                'languages': languages,
                'dominant_language': languages[0] if languages else None,
                'confidence_scores': [lang.get('Score', 0) for lang in languages]
            }
            
            # Get highest confidence language
            dominant_lang = languages[0] if languages else {'LanguageCode': 'unknown', 'Score': 0}
            confidence = dominant_lang.get('Score', 0)
            
            result = ComprehendAnalysisResult(
                analysis_type='language',
                data=language_data,
                confidence_score=confidence,
                processing_time=processing_time,
                language_code=dominant_lang.get('LanguageCode', 'unknown'),
                metadata={'text_length': len(text), 'sample_length': len(sample_text)}
            )
            
            logger.info(f"Language detection completed in {processing_time:.2f}s. Language: {dominant_lang.get('LanguageCode', 'unknown')}")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Comprehend language error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Language detection failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def classify_document(self, text: str, language_code: str = 'en') -> ComprehendAnalysisResult:
        """
        Classify document using Amazon Comprehend's built-in classifier.
        Note: This requires a custom classification model to be trained.
        
        Args:
            text: Text to classify.
            language_code: Language code.
            
        Returns:
            ComprehendAnalysisResult with classification data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting document classification with Comprehend")
            
            # For demo purposes, we'll use a combination of other analyses
            # In production, you would use a trained custom classifier
            
            # Get entities and key phrases for classification
            entities_result = self.detect_entities(text, language_code)
            phrases_result = self.detect_key_phrases(text, language_code)
            
            processing_time = time.time() - start_time
            
            # Simple rule-based classification based on entities and phrases
            classification = self._rule_based_classification(
                entities_result.data, 
                phrases_result.data, 
                text
            )
            
            result = ComprehendAnalysisResult(
                analysis_type='classification',
                data=classification,
                confidence_score=classification.get('confidence', 0),
                processing_time=processing_time,
                language_code=language_code,
                metadata={'text_length': len(text)}
            )
            
            logger.info(f"Document classification completed in {processing_time:.2f}s. Category: {classification.get('primary_category', 'unknown')}")
            return result
            
        except Exception as e:
            error_msg = f"Document classification failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def _rule_based_classification(
        self, 
        entities_data: Dict[str, Any], 
        phrases_data: Dict[str, Any], 
        text: str
    ) -> Dict[str, Any]:
        """Simple rule-based document classification."""
        
        # Categories and their indicators
        categories = {
            'business': ['revenue', 'profit', 'company', 'business', 'sales', 'market', 'financial'],
            'legal': ['contract', 'agreement', 'law', 'legal', 'terms', 'conditions', 'liability'],
            'technical': ['system', 'software', 'technology', 'development', 'technical', 'code'],
            'medical': ['patient', 'medical', 'health', 'treatment', 'diagnosis', 'clinical'],
            'academic': ['research', 'study', 'analysis', 'paper', 'academic', 'university'],
            'news': ['report', 'news', 'article', 'journalist', 'story', 'breaking']
        }
        
        text_lower = text.lower()
        scores = {}
        
        # Score based on keyword presence
        for category, keywords in categories.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            scores[category] = score
        
        # Add entity-based scoring
        entities_by_type = entities_data.get('entities_by_type', {})
        
        # Business indicators
        if entities_by_type.get('ORGANIZATION') or entities_by_type.get('COMMERCIAL_ITEM'):
            scores['business'] += 2
        
        # Legal indicators
        if any('contract' in entity['text'].lower() or 'agreement' in entity['text'].lower() 
               for entity in entities_by_type.get('OTHER', [])):
            scores['legal'] += 3
        
        # Find primary category
        primary_category = max(scores, key=scores.get) if scores else 'general'
        max_score = scores.get(primary_category, 0)
        
        # Calculate confidence (normalize score)
        total_possible = len(categories[primary_category]) + 3  # keywords + entity bonuses
        confidence = min(max_score / total_possible, 1.0) if total_possible > 0 else 0
        
        return {
            'primary_category': primary_category,
            'confidence': confidence,
            'category_scores': scores,
            'secondary_categories': sorted(
                [(cat, score) for cat, score in scores.items() if cat != primary_category],
                key=lambda x: x[1],
                reverse=True
            )[:3]
        }
    
    def analyze_syntax(self, text: str, language_code: str = 'en') -> ComprehendAnalysisResult:
        """
        Analyze syntax (parts of speech) in text using Amazon Comprehend.
        
        Args:
            text: Text to analyze.
            language_code: Language code.
            
        Returns:
            ComprehendAnalysisResult with syntax data.
        """
        start_time = time.time()
        
        try:
            logger.info("Starting syntax analysis with Comprehend")
            
            # Truncate text if too long
            if len(text) > 5000:
                text = text[:5000]
                logger.warning("Text truncated to 5000 characters for syntax analysis")
            
            response = self.comprehend_client.detect_syntax(
                Text=text,
                LanguageCode=language_code
            )
            
            processing_time = time.time() - start_time
            
            # Process syntax tokens
            syntax_tokens = []
            pos_counts = {}
            
            for token in response.get('SyntaxTokens', []):
                token_data = {
                    'text': token.get('Text', ''),
                    'part_of_speech': token.get('PartOfSpeech', {}).get('Tag', ''),
                    'score': token.get('PartOfSpeech', {}).get('Score', 0),
                    'begin_offset': token.get('BeginOffset', 0),
                    'end_offset': token.get('EndOffset', 0)
                }
                syntax_tokens.append(token_data)
                
                # Count parts of speech
                pos_tag = token_data['part_of_speech']
                pos_counts[pos_tag] = pos_counts.get(pos_tag, 0) + 1
            
            syntax_data = {
                'syntax_tokens': syntax_tokens,
                'total_tokens': len(syntax_tokens),
                'pos_counts': pos_counts,
                'most_common_pos': max(pos_counts, key=pos_counts.get) if pos_counts else None
            }
            
            # Calculate average confidence
            avg_confidence = sum(token['score'] for token in syntax_tokens) / len(syntax_tokens) if syntax_tokens else 0
            
            result = ComprehendAnalysisResult(
                analysis_type='syntax',
                data=syntax_data,
                confidence_score=avg_confidence,
                processing_time=processing_time,
                language_code=language_code,
                metadata={'text_length': len(text), 'token_count': len(syntax_tokens)}
            )
            
            logger.info(f"Syntax analysis completed in {processing_time:.2f}s. Found {len(syntax_tokens)} tokens")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Comprehend syntax error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
        except Exception as e:
            error_msg = f"Syntax analysis failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def comprehensive_analysis(self, text: str, language_code: str = 'en') -> Dict[str, ComprehendAnalysisResult]:
        """
        Perform comprehensive NLP analysis using all available Comprehend features.
        
        Args:
            text: Text to analyze.
            language_code: Language code.
            
        Returns:
            Dictionary of analysis results.
        """
        try:
            logger.info("Starting comprehensive Comprehend analysis")
            
            results = {}
            
            # Language detection (auto-detect if not specified)
            if language_code == 'auto':
                lang_result = self.detect_language(text)
                detected_lang = lang_result.language_code
                results['language'] = lang_result
            else:
                detected_lang = language_code
            
            # Run all analyses
            analyses = [
                ('sentiment', self.detect_sentiment),
                ('entities', self.detect_entities),
                ('key_phrases', self.detect_key_phrases),
                ('syntax', self.analyze_syntax),
                ('classification', self.classify_document)
            ]
            
            for analysis_name, analysis_func in analyses:
                try:
                    result = analysis_func(text, detected_lang)
                    results[analysis_name] = result
                    logger.info(f"Completed {analysis_name} analysis")
                except Exception as e:
                    logger.error(f"Failed {analysis_name} analysis: {str(e)}")
                    # Continue with other analyses
            
            logger.info(f"Comprehensive analysis completed. Performed {len(results)} analyses")
            return results
            
        except Exception as e:
            error_msg = f"Comprehensive analysis failed: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg) from e
    
    def test_connection(self) -> bool:
        """
        Test Amazon Comprehend connection.
        
        Returns:
            True if connection is successful, False otherwise.
        """
        try:
            # Test with a simple sentiment analysis
            test_text = "This is a test message for Amazon Comprehend."
            result = self.detect_sentiment(test_text)
            
            if result and result.data:
                logger.info("Comprehend connection test successful")
                return True
            else:
                logger.error("Comprehend connection test failed: no data returned")
                return False
                
        except Exception as e:
            logger.error(f"Comprehend connection test failed: {str(e)}")
            return False
    
    def get_service_info(self) -> Dict[str, Any]:
        """
        Get information about Comprehend service configuration.
        
        Returns:
            Dictionary with service information.
        """
        return {
            "service_name": "Amazon Comprehend",
            "region": settings.AWS_REGION,
            "features": [
                "sentiment_analysis",
                "entity_detection",
                "key_phrase_detection",
                "language_detection",
                "syntax_analysis",
                "document_classification"
            ],
            "supported_languages": [
                "en", "es", "fr", "de", "it", "pt", "ar", "hi", "ja", "ko", "zh", "zh-TW"
            ],
            "is_initialized": self._comprehend_client is not None
        }
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self._comprehend_client = None
        logger.info("ComprehendService cleaned up")


# Global Comprehend service instance
comprehend_service = ComprehendService()