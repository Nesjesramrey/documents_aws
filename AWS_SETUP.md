# AWS Setup Guide

This guide will help you set up AWS services for the Document Processing Application.

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI installed and configured (optional but recommended)
- Basic understanding of AWS IAM, S3, and AI services

## Required AWS Services

### 1. Amazon Textract
- **Purpose**: OCR and document text extraction
- **Permissions needed**: `textract:DetectDocumentText`, `textract:AnalyzeDocument`
- **Supported formats**: PDF, PNG, JPG, TIFF, BMP

### 2. Amazon Bedrock
- **Purpose**: LLM-powered summarization and question answering
- **Permissions needed**: `bedrock:InvokeModel`, `bedrock:ListFoundationModels`
- **Available models**: Claude 3, Amazon Titan, AI21 Jurassic, Cohere Command

### 3. Amazon Comprehend
- **Purpose**: NLP analysis (sentiment, entities, key phrases)
- **Permissions needed**: `comprehend:DetectSentiment`, `comprehend:DetectEntities`, `comprehend:DetectKeyPhrases`

### 4. Amazon S3 (Optional)
- **Purpose**: Document storage and temporary file handling
- **Permissions needed**: `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject`

## Setup Steps

### Step 1: Create IAM User

1. Go to AWS IAM Console
2. Create a new user for the application
3. Attach the following custom policy:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "textract:DetectDocumentText",
                "textract:AnalyzeDocument",
                "textract:StartDocumentTextDetection",
                "textract:GetDocumentTextDetection"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:ListFoundationModels"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "comprehend:DetectSentiment",
                "comprehend:DetectEntities",
                "comprehend:DetectKeyPhrases",
                "comprehend:DetectDominantLanguage",
                "comprehend:DetectSyntax"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::your-bucket-name",
                "arn:aws:s3:::your-bucket-name/*"
            ]
        }
    ]
}
```

4. Generate access keys for the user
5. Save the Access Key ID and Secret Access Key securely

### Step 2: Enable Bedrock Models

1. Go to Amazon Bedrock Console
2. Navigate to "Model access" in the left sidebar
3. Request access to the models you want to use:
   - **Anthropic Claude 3 Sonnet** (recommended)
   - **Amazon Titan Text Express**
   - **AI21 Jurassic-2** (optional)
   - **Cohere Command** (optional)

4. Wait for model access approval (usually takes a few minutes)

### Step 3: Create S3 Bucket (Optional)

1. Go to Amazon S3 Console
2. Create a new bucket:
   - Choose a unique name (e.g., `my-app-document-processing`)
   - Select your preferred region
   - Keep default settings for now

3. Update the IAM policy with your actual bucket name

### Step 4: Configure Environment Variables

Create a `.env` file in your project root:

```bash
# AWS Credentials
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_REGION=us-east-1

# AWS Services
USE_AWS_TEXTRACT=true
USE_AWS_BEDROCK=true
USE_AWS_COMPREHEND=true

# S3 Configuration (optional)
AWS_S3_BUCKET=your-bucket-name

# Bedrock Model Configuration
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Textract Features
AWS_TEXTRACT_FEATURES=TABLES,FORMS
```

## Regional Availability

Not all AWS services are available in all regions. Check the following:

### Recommended Regions:
- **us-east-1** (Virginia) - All services available
- **us-west-2** (Oregon) - All services available
- **eu-west-1** (Ireland) - All services available

### Service Availability:
- **Textract**: Available in most regions
- **Bedrock**: Limited regions (us-east-1, us-west-2, eu-west-1, etc.)
- **Comprehend**: Available in most regions

## Cost Optimization

### Textract Pricing:
- **Detect Text**: $1.50 per 1,000 pages
- **Analyze Document**: $15.00 per 1,000 pages (for forms/tables)

### Bedrock Pricing:
- **Claude 3 Sonnet**: ~$0.003 per 1K input tokens, ~$0.015 per 1K output tokens
- **Titan Text**: ~$0.0008 per 1K input tokens, ~$0.0016 per 1K output tokens

### Comprehend Pricing:
- **Standard requests**: $0.0001 per unit (100 characters)

### Cost Saving Tips:
1. Use caching to avoid redundant API calls
2. Choose appropriate Bedrock models (Titan is cheaper than Claude)
3. Process only necessary document features with Textract
4. Monitor usage with AWS Cost Explorer

## Testing Your Setup

1. Run the application:
   ```bash
   streamlit run app.py
   ```

2. Go to the "AWS AI Features" tab
3. Click "Test AWS Services" to verify connectivity
4. Upload a test document and try the AWS IDP pipeline

## Troubleshooting

### Common Issues:

1. **Permission Denied Errors**
   - Check IAM policies
   - Verify service availability in your region
   - Ensure Bedrock model access is approved

2. **Model Access Denied**
   - Request model access in Bedrock console
   - Wait for approval (can take several minutes)
   - Try a different model if one is not available

3. **S3 Errors**
   - Check bucket permissions
   - Verify bucket name in environment variables
   - Ensure bucket exists in the correct region

4. **Rate Limiting**
   - Implement exponential backoff
   - Consider using multiple regions
   - Monitor usage and adjust request patterns

### Debug Mode:
Enable debug mode in the application to see detailed error messages and AWS API responses.

## Security Best Practices

1. **Use IAM Roles** instead of access keys when possible (e.g., on EC2)
2. **Rotate access keys** regularly
3. **Use least privilege principle** for IAM policies
4. **Enable CloudTrail** for auditing API calls
5. **Use VPC endpoints** for private network access
6. **Encrypt S3 buckets** with KMS keys
7. **Monitor costs** and set up billing alerts

## Additional Resources

- [AWS Textract Developer Guide](https://docs.aws.amazon.com/textract/)
- [Amazon Bedrock User Guide](https://docs.aws.amazon.com/bedrock/)
- [Amazon Comprehend Developer Guide](https://docs.aws.amazon.com/comprehend/)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [AWS Cost Management](https://docs.aws.amazon.com/cost-management/)

## Support

If you encounter issues:
1. Check the AWS Service Health Dashboard
2. Review AWS CloudWatch logs
3. Enable debug logging in the application
4. Consult AWS documentation and forums
5. Consider AWS Support if you have a support plan