# Document Processing Application

A Streamlit-based document processing application that demonstrates AWS Intelligent Document Processing (IDP) capabilities using Amazon Textract, Bedrock, Comprehend, and S3.

## Features

- **Multi-format Document Processing**: Support for PDF, DOCX, TXT files and images
- **AWS Textract OCR**: Extract text from scanned documents, images, forms, and tables
- **Amazon Bedrock AI**: Generate summaries and answer questions using Claude, Titan, and other foundation models
- **Amazon Comprehend NLP**: Sentiment analysis, entity detection, and key phrase extraction
- **Amazon S3 Storage**: Secure cloud storage for documents and processing results
- **AWS IDP Pipeline**: Complete intelligent document processing workflow
- **Real-time Service Monitoring**: Track AWS service availability and performance
- **Export Capabilities**: Export results to CSV and JSON formats

## Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd document-processing-app
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Create .env file with your AWS credentials and configuration
   # See AWS_SETUP.md for detailed setup instructions
   ```

5. **Run the application**
   ```bash
   streamlit run app.py
   ```

## Configuration

The application uses environment variables for configuration. Create a `.env` file with the following:

### AWS Configuration (Required)
- `AWS_ACCESS_KEY_ID`: Your AWS access key ID
- `AWS_SECRET_ACCESS_KEY`: Your AWS secret access key
- `AWS_REGION`: AWS region (default: us-east-1)
- `AWS_S3_BUCKET`: S3 bucket name for document storage (optional)

### AWS Service Settings
- `USE_AWS_TEXTRACT`: Enable AWS Textract OCR (default: true)
- `USE_AWS_BEDROCK`: Enable Amazon Bedrock LLM (default: true)
- `USE_AWS_COMPREHEND`: Enable Amazon Comprehend NLP (default: true)
- `AWS_BEDROCK_MODEL_ID`: Bedrock model to use (default: anthropic.claude-3-sonnet-20240229-v1:0)
- `AWS_TEXTRACT_FEATURES`: Textract features (default: TABLES,FORMS)

### Application Settings
- `MAX_FILE_SIZE_MB`: Maximum file upload size (default: 10MB)
- `CACHE_ENABLED`: Enable caching for AI operations (default: True)

## Project Structure

```
document-processing-app/
├── app.py                 # Main Streamlit application
├── components/            # UI components
├── services/             # Business logic services
├── processors/           # Document processing modules
├── ai/                   # AI processing components
├── utils/                # Utility functions
├── config/               # Configuration management
├── tests/                # Test suite
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Documentation

### User Documentation
- **[User Guide](docs/USER_GUIDE.md)**: Comprehensive guide for end users
- **[Usage Examples](docs/USAGE_EXAMPLES.md)**: Practical examples and workflows
- **[Deployment Guide](DEPLOYMENT.md)**: Production deployment instructions

### Developer Documentation
- **[API Documentation](docs/API_DOCUMENTATION.md)**: Complete API reference and integration guide
- **[Architecture Overview](docs/ARCHITECTURE.md)**: System design and component details

## Development

### Running Tests

#### Quick Test Run
```bash
pytest tests/
```

#### Comprehensive Test Suite
```bash
python tests/run_comprehensive_tests.py
```

This runs all test suites including:
- Unit tests for individual components
- Integration tests for complete workflows
- End-to-end tests for the full pipeline
- Performance and benchmarking tests

#### Test Coverage
```bash
pytest --cov=. --cov-report=html tests/
```

### Code Quality

#### Code Formatting
```bash
black .
flake8 .
```

#### Type Checking
```bash
mypy .
```

### Adding New Document Types
1. Create a new processor in `processors/`
2. Update the document factory in `processors/document_factory.py`
3. Add comprehensive tests in `tests/unit/`
4. Update documentation with new format support

### Sample Documents
The `tests/fixtures/` directory contains sample documents for testing:
- `sample.txt` - Basic text document
- `sample_business_report.txt` - Quarterly business report
- `sample_research_paper.txt` - Academic research paper
- `sample_educational_content.txt` - Educational course material

## Testing

### Test Structure
```
tests/
├── unit/                    # Individual component tests
├── integration/            # Service integration tests
├── performance/           # Performance benchmarks
├── fixtures/             # Sample documents and test data
└── run_comprehensive_tests.py  # Complete test runner
```

### Key Test Files
- `test_complete_user_workflows.py` - End-to-end user scenarios
- `test_end_to_end_pipeline.py` - Complete document processing pipeline
- `test_ai_service_integration.py` - AI service integration tests
- `test_error_handling_integration.py` - Error handling workflows

## License

This project is for demonstration purposes.