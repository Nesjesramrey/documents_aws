"""
AWS IDP Example - Demonstrates how to use the AWS Intelligent Document Processing functionality.
This example matches the user's original request for AWS IDP implementation.
"""

import os
import sys
import json
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from services.aws_idp_service import AWSIntelligentDocumentProcessing, IDPProcessingOptions, process_document
from config.settings import settings


def main():
    """Main example function demonstrating AWS IDP usage."""
    
    print("🔸 AWS Intelligent Document Processing Example")
    print("=" * 50)
    
    # Example 1: Basic AWS IDP Pipeline (matches user's example)
    print("\n1. Basic AWS IDP Pipeline")
    print("-" * 30)
    
    # This is the equivalent of the user's example:
    # def process_document(document_path):
    #     # 1. Extracción con Textract
    #     textract = boto3.client('textract')
    #     response = textract.analyze_document(...)
    #     
    #     # 2. Enriquecimiento con Bedrock
    #     bedrock = boto3.client('bedrock-runtime')
    #     enriched_data = bedrock.invoke_model(...)
    #     
    #     return enriched_data
    
    document_path = "sample_document.pdf"  # Replace with actual document
    
    try:
        # Process document using the simple function
        result = process_document(document_path)
        
        print("✅ Basic pipeline completed!")
        print(f"Processing time: {result.get('processing_time', 0):.2f}s")
        
        if result.get('textract_data'):
            text_length = result['textract_data'].get('text_length', 0)
            print(f"Text extracted: {text_length:,} characters")
        
        if result.get('bedrock_data'):
            if 'summary' in result['bedrock_data']:
                summary = result['bedrock_data']['summary']['text']
                print(f"Summary: {summary[:100]}...")
        
    except Exception as e:
        print(f"❌ Basic pipeline failed: {e}")
    
    # Example 2: Advanced AWS IDP with Custom Options
    print("\n2. Advanced AWS IDP Processing")
    print("-" * 30)
    
    # Initialize the AWS IDP service
    aws_idp = AWSIntelligentDocumentProcessing()
    
    # Create custom processing options
    options = IDPProcessingOptions(
        use_textract=True,
        use_bedrock=True,
        use_comprehend=True,
        use_s3_storage=True,
        
        # Textract options
        textract_features=['TABLES', 'FORMS'],
        async_processing=False,
        
        # Bedrock options
        bedrock_model_id='anthropic.claude-3-sonnet-20240229-v1:0',
        generate_summary=True,
        extract_entities=True,
        answer_questions=[
            "What is the main topic of this document?",
            "Who are the key people mentioned?",
            "What are the important dates?"
        ],
        
        # Comprehend options
        analyze_sentiment=True,
        detect_entities=True,
        detect_key_phrases=True,
        detect_language=True,
        
        # Output options
        include_raw_responses=True,
        save_to_s3=True,
        cleanup_temp_files=True
    )
    
    try:
        # Process with advanced options
        result = aws_idp.process_document(document_path, options)
        
        print("✅ Advanced processing completed!")
        print(f"Processing time: {result.processing_time:.2f}s")
        print(f"Services used: {result.metadata.get('services_used', [])}")
        
        # Display results
        if result.textract_data:
            print(f"\n📄 Textract Results:")
            print(f"  - Text length: {result.textract_data.get('text_length', 0):,} chars")
            if 'tables' in result.textract_data:
                print(f"  - Tables found: {len(result.textract_data['tables'])}")
            if 'forms' in result.textract_data:
                print(f"  - Form fields: {len(result.textract_data['forms'])}")
        
        if result.bedrock_data:
            print(f"\n🤖 Bedrock Results:")
            if 'summary' in result.bedrock_data:
                summary_words = result.bedrock_data['summary'].get('word_count', 0)
                print(f"  - Summary: {summary_words} words")
            
            if 'entities' in result.bedrock_data:
                print(f"  - Entities extracted: Available")
            
            if 'qa_results' in result.bedrock_data:
                print(f"  - Questions answered: {len(result.bedrock_data['qa_results'])}")
        
        if result.comprehend_data:
            print(f"\n🧠 Comprehend Results:")
            if 'sentiment' in result.comprehend_data:
                sentiment = result.comprehend_data['sentiment'].get('sentiment', 'Unknown')
                print(f"  - Sentiment: {sentiment}")
            
            if 'entities' in result.comprehend_data:
                entity_count = result.comprehend_data['entities'].get('total_entities', 0)
                print(f"  - Entities detected: {entity_count}")
            
            if 'key_phrases' in result.comprehend_data:
                phrase_count = result.comprehend_data['key_phrases'].get('total_phrases', 0)
                print(f"  - Key phrases: {phrase_count}")
        
        if result.s3_data:
            print(f"\n☁️ S3 Results:")
            if result.s3_data.get('success'):
                print(f"  - Uploaded to: s3://{result.s3_data.get('bucket')}/{result.s3_data.get('key')}")
                print(f"  - File size: {result.s3_data.get('size', 0):,} bytes")
            else:
                print(f"  - Upload failed: {result.s3_data.get('error')}")
        
        # Show errors if any
        if result.errors:
            print(f"\n⚠️ Errors encountered:")
            for error in result.errors:
                print(f"  - {error}")
        
        # Save results to file
        output_file = f"aws_idp_results_{int(time.time())}.json"
        save_results_to_file(result, output_file)
        print(f"\n💾 Results saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Advanced processing failed: {e}")
    
    # Example 3: Service Status and Testing
    print("\n3. AWS Service Status")
    print("-" * 30)
    
    try:
        # Test all services
        test_results = aws_idp.test_all_services()
        
        print("Service connectivity tests:")
        for service, status in test_results.items():
            if service == 'overall':
                continue
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {service.title()}: {'Connected' if status else 'Failed'}")
        
        overall_status = test_results.get('overall', False)
        print(f"\nOverall status: {'🎉 All services working' if overall_status else '⚠️ Some services unavailable'}")
        
        # Get detailed service status
        status = aws_idp.get_service_status()
        print(f"\nConfiguration:")
        config = status['configuration']
        print(f"  - Region: {config['region']}")
        print(f"  - S3 Bucket: {config['s3_bucket'] or 'Not configured'}")
        print(f"  - Bedrock Model: {config['bedrock_model']}")
        
    except Exception as e:
        print(f"❌ Service status check failed: {e}")
    
    # Example 4: Processing from S3
    print("\n4. Processing Document from S3")
    print("-" * 30)
    
    try:
        # Example S3 processing (if S3 is configured)
        if settings.AWS_S3_BUCKET:
            s3_bucket = settings.AWS_S3_BUCKET
            s3_key = "sample-documents/test.pdf"  # Replace with actual S3 object
            
            result = aws_idp.process_document_from_s3(s3_bucket, s3_key)
            
            print(f"✅ S3 document processed!")
            print(f"Source: s3://{s3_bucket}/{s3_key}")
            print(f"Processing time: {result.processing_time:.2f}s")
        else:
            print("S3 bucket not configured - skipping S3 example")
            
    except Exception as e:
        print(f"❌ S3 processing failed: {e}")


def save_results_to_file(result, filename):
    """Save AWS IDP results to a JSON file."""
    try:
        # Convert result to dictionary
        result_dict = {
            'document_info': result.document_info,
            'textract_data': result.textract_data,
            'bedrock_data': result.bedrock_data,
            'comprehend_data': result.comprehend_data,
            's3_data': result.s3_data,
            'processing_time': result.processing_time,
            'errors': result.errors,
            'metadata': result.metadata
        }
        
        # Save to file
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, indent=2, default=str)
            
    except Exception as e:
        print(f"Failed to save results: {e}")


def check_configuration():
    """Check if AWS IDP is properly configured."""
    print("🔧 AWS IDP Configuration Check")
    print("=" * 40)
    
    # Check environment variables
    required_vars = ['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_REGION']
    optional_vars = ['AWS_S3_BUCKET']
    
    print("Required environment variables:")
    all_required_set = True
    for var in required_vars:
        value = os.getenv(var)
        status = "✅ Set" if value else "❌ Missing"
        print(f"  {var}: {status}")
        if not value:
            all_required_set = False
    
    print("\nOptional environment variables:")
    for var in optional_vars:
        value = os.getenv(var)
        status = "✅ Set" if value else "⚠️ Not set"
        print(f"  {var}: {status}")
    
    # Check settings
    print(f"\nAWS IDP Settings:")
    print(f"  - USE_AWS_TEXTRACT: {settings.USE_AWS_TEXTRACT}")
    print(f"  - USE_AWS_BEDROCK: {settings.USE_AWS_BEDROCK}")
    print(f"  - USE_AWS_COMPREHEND: {settings.USE_AWS_COMPREHEND}")
    print(f"  - AWS_BEDROCK_MODEL_ID: {settings.AWS_BEDROCK_MODEL_ID}")
    print(f"  - AWS_TEXTRACT_FEATURES: {settings.AWS_TEXTRACT_FEATURES}")
    
    if not all_required_set:
        print("\n❌ Configuration incomplete. Please set missing environment variables.")
        print("\nExample .env file:")
        print("""
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
AWS_S3_BUCKET=my-document-bucket
USE_AWS_TEXTRACT=true
USE_AWS_BEDROCK=true
USE_AWS_COMPREHEND=true
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
AWS_TEXTRACT_FEATURES=TABLES,FORMS
        """)
        return False
    
    print("\n✅ Configuration looks good!")
    return True


if __name__ == "__main__":
    # Check configuration first
    if check_configuration():
        print("\n" + "=" * 60)
        main()
    else:
        print("\nPlease fix configuration issues before running examples.")
        
    print("\n🔸 AWS IDP Example completed!")