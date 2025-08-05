# Document Processing Application - API Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Core Services](#core-services)
4. [Document Processing](#document-processing)
5. [AI Services](#ai-services)
6. [Error Handling](#error-handling)
7. [Configuration](#configuration)
8. [Examples](#examples)

## Overview

The Document Processing Application provides a comprehensive API for document analysis and AI-powered content processing. This documentation covers the internal API structure, service interfaces, and integration patterns.

### Key Components

- **Document Service**: Handles file upload, processing, and content extraction
- **AI Service**: Provides summarization, Q&A, and data extraction capabilities
- **Processor Factory**: Creates appropriate processors for different document types
- **Error Handler**: Manages error handling and user-friendly messaging
- **Configuration**: Manages application settings and environment variables

## Architecture

### Service Layer Architecture

```mermaid
graph TB
    A[Streamlit UI] --> B[Document Service]
    A --> C[AI Service]
    B --> D[Processor Factory]
    D --> E[TXT Processor]
    D --> F[PDF Processor]
    D --> G[DOCX Processor]
    C --> H[LangChain Manager]
    H --> I[OpenAI API]
    B --> J[Error Handler]
    C --> J
```

### Data Flow

1. **Upload**: User uploads document through Streamlit UI
2. **Processing**: Document Service routes to appropriate processor
3. **Extraction**: Processor extracts text and metadata
4. **AI Processing**: AI Service processes content using LangChain
5. **Results**: Processed results returned to UI

## Core Services

### Document Service

The `DocumentService` class handles all document-related operations.

#### Class Definition

```python
class DocumentService:
    def __init__(self):
        self.processor_factory = DocumentProcessorFactory()
        self.error_handler = ErrorHandler()
    
    def process_document(self, file_data: BytesIO, filename: str) -> ProcessedDocument
    def get_document_metadata(self, file_data: BytesIO, filename: str) -> Dict[str, Any]
    def validate_file(self, file_data: BytesIO, filename: str) -> bool
```

#### Methods

##### `process_document(file_data, filename)`

Processes an uploaded document and extracts content.

**Parameters:**
- `file_data` (BytesIO): File content as bytes
- `filename` (str): Original filename with extension

**Returns:**
- `ProcessedDocument`: Processed document object

**Raises:**
- `FileUploadError`: Invalid file format or size
- `ProcessingError`: Document processing failed

**Example:**
```python
from io import BytesIO
from services.document_service import DocumentService

service = DocumentService()
file_data = BytesIO(b"Sample document content")
result = service.process_document(file_data, "sample.txt")

print(f"Processed: {result.filename}")
print(f"Words: {result.word_count}")
print(f"Content: {result.content[:100]}...")
```

##### `get_document_metadata(file_data, filename)`

Extracts metadata without full processing.

**Parameters:**
- `file_data` (BytesIO): File content
- `filename` (str): Filename with extension

**Returns:**
- `Dict[str, Any]`: Metadata dictionary

**Example:**
```python
metadata = service.get_document_metadata(file_data, "document.pdf")
print(f"Pages: {metadata.get('page_count')}")
print(f"Size: {metadata.get('file_size')} bytes")
```

##### `validate_file(file_data, filename)`

Validates file format and size.

**Parameters:**
- `file_data` (BytesIO): File content
- `filename` (str): Filename

**Returns:**
- `bool`: True if valid, False otherwise

### AI Service

The `AIService` class provides AI-powered document analysis capabilities.

#### Class Definition

```python
class AIService:
    def __init__(self):
        self.langchain_manager = LangChainManager()
        self.cache = AICache()
        self.rate_limiter = RateLimiter()
    
    def generate_summary(self, document: ProcessedDocument, options: SummaryOptions = None) -> SummaryResult
    def answer_question(self, document: ProcessedDocument, question: str, options: QAOptions = None) -> QAResult
    def extract_data(self, document: ProcessedDocument, options: ExtractionOptions = None) -> ExtractionResult
```

#### Methods

##### `generate_summary(document, options)`

Generates a summary of the document content.

**Parameters:**
- `document` (ProcessedDocument): Processed document
- `options` (SummaryOptions, optional): Summary configuration

**Returns:**
- `SummaryResult`: Summary result object

**Example:**
```python
from services.ai_service import AIService, SummaryOptions

ai_service = AIService()
options = SummaryOptions(
    summary_type="executive",
    max_length=200,
    focus_areas=["key findings", "recommendations"]
)

result = ai_service.generate_summary(processed_doc, options)
print(f"Summary: {result.summary}")
print(f"Processing time: {result.processing_time}s")
```

##### `answer_question(document, question, options)`

Answers questions about document content.

**Parameters:**
- `document` (ProcessedDocument): Processed document
- `question` (str): Question to answer
- `options` (QAOptions, optional): Q&A configuration

**Returns:**
- `QAResult`: Question answering result

**Example:**
```python
from services.ai_service import QAOptions

options = QAOptions(
    qa_type="factual",
    include_confidence=True,
    max_answer_length=150
)

result = ai_service.answer_question(processed_doc, "What is the main conclusion?", options)
print(f"Question: {result.question}")
print(f"Answer: {result.answer}")
print(f"Confidence: {result.confidence}")
```

##### `extract_data(document, options)`

Extracts structured data from document content.

**Parameters:**
- `document` (ProcessedDocument): Processed document
- `options` (ExtractionOptions, optional): Extraction configuration

**Returns:**
- `ExtractionResult`: Data extraction result

**Example:**
```python
from services.ai_service import ExtractionOptions

options = ExtractionOptions(
    extraction_types=["entities", "dates", "numbers"],
    output_format="json",
    include_confidence=True
)

result = ai_service.extract_data(processed_doc, options)
print(f"Extracted data: {result.extracted_data}")
print(f"Entities found: {len(result.extracted_data.get('entities', []))}")
```

## Document Processing

### Processor Factory

The `DocumentProcessorFactory` creates appropriate processors based on file type.

#### Usage

```python
from processors.document_factory import DocumentProcessorFactory

factory = DocumentProcessorFactory()

# Get processor for specific file type
txt_processor = factory.get_processor('txt')
pdf_processor = factory.get_processor('pdf')
docx_processor = factory.get_processor('docx')

# Process document
result = txt_processor.process_document('/path/to/file.txt')
```

### Individual Processors

#### TXT Processor

Handles plain text files.

```python
from processors.txt_processor import TXTProcessor

processor = TXTProcessor()
result = processor.process_document('document.txt')

# Access results
print(f"Content: {result.content}")
print(f"Word count: {result.word_count}")
print(f"Metadata: {result.metadata}")
```

#### PDF Processor

Handles PDF documents using PyPDF2.

```python
from processors.pdf_processor import PDFProcessor

processor = PDFProcessor()
result = processor.process_document('document.pdf')

# PDF-specific metadata
print(f"Pages: {result.page_count}")
print(f"Title: {result.metadata.get('title')}")
print(f"Author: {result.metadata.get('author')}")
```

#### DOCX Processor

Handles Microsoft Word documents.

```python
from processors.docx_processor import DOCXProcessor

processor = DOCXProcessor()
result = processor.process_document('document.docx')

# DOCX-specific features
print(f"Paragraphs: {len(result.metadata.get('paragraphs', []))}")
print(f"Tables: {result.metadata.get('table_count', 0)}")
```

## AI Services

### LangChain Integration

The `LangChainManager` handles all LangChain operations.

#### Configuration

```python
from ai.langchain_integration import LangChainManager

manager = LangChainManager()

# Initialize with specific model
manager.initialize_llm("gpt-4")

# Create chains
summary_chain = manager.create_summary_chain()
qa_chain = manager.create_qa_chain()
extraction_chain = manager.create_extraction_chain()
```

#### Custom Chains

```python
# Create custom chain with specific prompt
custom_prompt = """
Analyze the following document and provide insights:
{text}

Focus on:
1. Key themes
2. Important facts
3. Actionable recommendations
"""

chain = manager.create_custom_chain(
    prompt_template=custom_prompt,
    output_parser="json"
)

result = chain.run({"text": document.content})
```

### Caching System

The AI service includes intelligent caching to improve performance.

#### Cache Configuration

```python
from services.ai_service import AICache

cache = AICache(
    cache_dir="./cache",
    max_size=1000,
    ttl=3600  # 1 hour
)

# Manual cache operations
cache.set("summary", summary_result, document_id="doc123")
cached_result = cache.get("summary", document_id="doc123")
cache.clear()
```

#### Cache Statistics

```python
stats = cache.get_stats()
print(f"Cache hits: {stats['hits']}")
print(f"Cache misses: {stats['misses']}")
print(f"Hit rate: {stats['hit_rate']:.2%}")
```

### Rate Limiting

Protect against API abuse with built-in rate limiting.

```python
from services.ai_service import RateLimiter

limiter = RateLimiter(
    max_requests=100,
    time_window=3600  # 1 hour
)

# Check if request is allowed
if limiter.is_allowed("user123"):
    # Process request
    result = ai_service.generate_summary(document)
else:
    # Handle rate limit
    remaining = limiter.get_remaining_requests("user123")
    print(f"Rate limited. {remaining} requests remaining.")
```

## Error Handling

### Error Types

The application defines specific error types for different scenarios.

#### FileUploadError

Raised when file upload or validation fails.

```python
from utils.error_handler import FileUploadError

try:
    result = document_service.process_document(file_data, filename)
except FileUploadError as e:
    print(f"Upload error: {e.message}")
    print(f"Error code: {e.error_code}")
    print(f"Details: {e.details}")
```

#### ProcessingError

Raised when document processing fails.

```python
from utils.error_handler import ProcessingError

try:
    result = processor.process_document(file_path)
except ProcessingError as e:
    print(f"Processing error: {e.message}")
    print(f"File: {e.details.get('filename')}")
```

#### AIServiceError

Raised when AI processing fails.

```python
from utils.error_handler import AIServiceError

try:
    result = ai_service.generate_summary(document)
except AIServiceError as e:
    print(f"AI error: {e.message}")
    print(f"Service: {e.details.get('service')}")
    print(f"Retry suggested: {e.details.get('retry_suggested')}")
```

### Error Handler

The `ErrorHandler` class provides centralized error management.

```python
from utils.error_handler import ErrorHandler

handler = ErrorHandler()

try:
    # Some operation that might fail
    result = risky_operation()
except Exception as e:
    # Handle error
    user_message = handler.create_user_message(e)
    handler.log_error(e, {"operation": "risky_operation", "user": "user123"})
    
    print(f"User message: {user_message}")
```

## Configuration

### Settings Management

Application settings are managed through the `settings` module.

```python
from config.settings import settings

# Access configuration
print(f"Max file size: {settings.MAX_FILE_SIZE_MB}MB")
print(f"Supported formats: {settings.SUPPORTED_FORMATS}")
print(f"Default model: {settings.DEFAULT_MODEL}")

# Environment-specific settings
if settings.DEBUG_MODE:
    print("Debug mode enabled")

if settings.CACHE_ENABLED:
    print(f"Cache TTL: {settings.CACHE_TTL} seconds")
```

### Environment Variables

Key environment variables for configuration:

```bash
# Required AWS Credentials
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_REGION=us-east-1

# AWS Services Configuration
USE_AWS_TEXTRACT=true
USE_AWS_BEDROCK=true
USE_AWS_COMPREHEND=true
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Optional Application Settings
MAX_FILE_SIZE_MB=10
CACHE_ENABLED=true
LOG_LEVEL=INFO
DEBUG_MODE=false
```

### Validation

Configuration validation ensures proper setup:

```python
from config.validation import validate_configuration

# Validate current configuration
is_valid, errors = validate_configuration()

if not is_valid:
    for error in errors:
        print(f"Configuration error: {error}")
else:
    print("Configuration is valid")
```

## Examples

### Complete Document Processing Workflow

```python
from io import BytesIO
from services.document_service import DocumentService
from services.ai_service import AIService, SummaryOptions, QAOptions

# Initialize services
doc_service = DocumentService()
ai_service = AIService()

# Process document
file_data = BytesIO(b"Your document content here...")
processed_doc = doc_service.process_document(file_data, "example.txt")

print(f"Processed document: {processed_doc.filename}")
print(f"Word count: {processed_doc.word_count}")

# Generate summary
summary_options = SummaryOptions(
    summary_type="executive",
    max_length=200
)
summary_result = ai_service.generate_summary(processed_doc, summary_options)
print(f"Summary: {summary_result.summary}")

# Answer questions
questions = [
    "What is the main topic?",
    "What are the key findings?",
    "What recommendations are made?"
]

for question in questions:
    qa_result = ai_service.answer_question(processed_doc, question)
    print(f"Q: {question}")
    print(f"A: {qa_result.answer}")
    print()

# Extract structured data
extraction_result = ai_service.extract_data(processed_doc)
print(f"Extracted data: {extraction_result.extracted_data}")
```

### Custom AI Processing

```python
from ai.langchain_integration import LangChainManager
from ai.prompts import create_custom_prompt

# Initialize LangChain manager
manager = LangChainManager()

# Create custom prompt for specific analysis
custom_prompt = create_custom_prompt(
    task="financial_analysis",
    instructions="Extract financial metrics and provide analysis",
    output_format="json"
)

# Create and run custom chain
chain = manager.create_custom_chain(prompt_template=custom_prompt)
result = chain.run({"text": document.content})

print(f"Custom analysis result: {result}")
```

### Batch Processing

```python
import os
from pathlib import Path

def process_document_batch(directory_path: str):
    """Process all documents in a directory."""
    doc_service = DocumentService()
    ai_service = AIService()
    
    results = []
    
    for file_path in Path(directory_path).glob("*"):
        if file_path.suffix.lower() in ['.txt', '.pdf', '.docx']:
            try:
                # Read file
                with open(file_path, 'rb') as f:
                    file_data = BytesIO(f.read())
                
                # Process document
                processed_doc = doc_service.process_document(
                    file_data, 
                    file_path.name
                )
                
                # Generate summary
                summary = ai_service.generate_summary(processed_doc)
                
                results.append({
                    'filename': file_path.name,
                    'word_count': processed_doc.word_count,
                    'summary': summary.summary,
                    'processing_time': summary.processing_time
                })
                
            except Exception as e:
                print(f"Error processing {file_path.name}: {e}")
    
    return results

# Usage
batch_results = process_document_batch("./documents")
for result in batch_results:
    print(f"File: {result['filename']}")
    print(f"Summary: {result['summary'][:100]}...")
    print()
```

### Error Handling Example

```python
from utils.error_handler import ErrorHandler, FileUploadError, AIServiceError

def safe_document_processing(file_data, filename):
    """Process document with comprehensive error handling."""
    error_handler = ErrorHandler()
    
    try:
        # Process document
        doc_service = DocumentService()
        processed_doc = doc_service.process_document(file_data, filename)
        
        # AI processing
        ai_service = AIService()
        summary = ai_service.generate_summary(processed_doc)
        
        return {
            'success': True,
            'document': processed_doc,
            'summary': summary
        }
        
    except FileUploadError as e:
        user_message = error_handler.handle_upload_error(e)
        error_handler.log_error(e, {'filename': filename})
        
        return {
            'success': False,
            'error_type': 'upload',
            'message': user_message
        }
        
    except AIServiceError as e:
        user_message = error_handler.handle_ai_error(e)
        error_handler.log_error(e, {'filename': filename, 'operation': 'summary'})
        
        return {
            'success': False,
            'error_type': 'ai_service',
            'message': user_message,
            'retry_suggested': True
        }
        
    except Exception as e:
        user_message = error_handler.create_user_message(e)
        error_handler.log_error(e, {'filename': filename, 'operation': 'general'})
        
        return {
            'success': False,
            'error_type': 'general',
            'message': user_message
        }

# Usage
result = safe_document_processing(file_data, "example.txt")
if result['success']:
    print(f"Success: {result['summary'].summary}")
else:
    print(f"Error ({result['error_type']}): {result['message']}")
```

---

*This API documentation provides comprehensive coverage of the Document Processing Application's internal APIs and integration patterns. For user-facing documentation, see the User Guide.*