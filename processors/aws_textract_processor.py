"""
AWS Textract processor for OCR-based document processing with advanced features.
"""
import os
import json
import time
from typing import Dict, Any, List, Optional
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from .base_processor import BaseProcessor, ProcessingError
from config.settings import settings
from utils.logging_config import get_logger


logger = get_logger(__name__)


class TextractProcessor(BaseProcessor):
    """Processor for documents using AWS Textract OCR capabilities."""
    
    def __init__(self):
        super().__init__()
        self.supported_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp']
        self._textract_client = None
        self._s3_client = None
        
        logger.info("TextractProcessor initialized")
    
    @property
    def textract_client(self):
        """Lazy initialization of Textract client."""
        if self._textract_client is None:
            try:
                self._textract_client = boto3.client(
                    'textract',
                    region_name=settings.AWS_REGION,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
                )
                logger.info(f"Textract client initialized for region: {settings.AWS_REGION}")
            except Exception as e:
                logger.error(f"Failed to initialize Textract client: {str(e)}")
                raise ProcessingError(f"Failed to initialize AWS Textract: {str(e)}")
        
        return self._textract_client
    
    @property
    def s3_client(self):
        """Lazy initialization of S3 client."""
        if self._s3_client is None:
            try:
                self._s3_client = boto3.client(
                    's3',
                    region_name=settings.AWS_REGION,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
                )
                logger.info(f"S3 client initialized for region: {settings.AWS_REGION}")
            except Exception as e:
                logger.error(f"Failed to initialize S3 client: {str(e)}")
                raise ProcessingError(f"Failed to initialize AWS S3: {str(e)}")
        
        return self._s3_client
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text content from document using AWS Textract.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Extracted text content
            
        Raises:
            ProcessingError: If text extraction fails
        """
        try:
            logger.info(f"Starting Textract text extraction for: {file_path}")
            
            # Check if file exists
            if not os.path.exists(file_path):
                raise ProcessingError(f"File not found: {file_path}")
            
            # Determine processing method based on file size
            file_size = os.path.getsize(file_path)
            max_sync_size = 5 * 1024 * 1024  # 5MB limit for synchronous processing
            
            if file_size <= max_sync_size:
                return self._extract_text_sync(file_path)
            else:
                return self._extract_text_async(file_path)
                
        except Exception as e:
            error_msg = f"Failed to extract text using Textract: {str(e)}"
            logger.error(error_msg)
            raise ProcessingError(error_msg)
    
    def _extract_text_sync(self, file_path: str) -> str:
        """Extract text using synchronous Textract API."""
        try:
            with open(file_path, 'rb') as file:
                document_bytes = file.read()
            
            # Call Textract detect_document_text for basic text extraction
            response = self.textract_client.detect_document_text(
                Document={'Bytes': document_bytes}
            )
            
            # Extract text from response
            text_content = []
            for block in response.get('Blocks', []):
                if block['BlockType'] == 'LINE':
                    text_content.append(block['Text'])
            
            extracted_text = '\n'.join(text_content)
            logger.info(f"Synchronous text extraction completed. Text length: {len(extracted_text)}")
            
            return extracted_text
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS Textract error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            raise ProcessingError(error_msg)
        except Exception as e:
            raise ProcessingError(f"Synchronous text extraction failed: {str(e)}")
    
    def _extract_text_async(self, file_path: str) -> str:
        """Extract text using asynchronous Textract API with S3."""
        try:
            if not settings.AWS_S3_BUCKET:
                raise ProcessingError("AWS S3 bucket not configured for async processing")
            
            # Upload file to S3
            s3_key = f"textract-input/{os.path.basename(file_path)}-{int(time.time())}"
            self.s3_client.upload_file(file_path, settings.AWS_S3_BUCKET, s3_key)
            
            logger.info(f"File uploaded to S3: s3://{settings.AWS_S3_BUCKET}/{s3_key}")
            
            # Start asynchronous text detection
            response = self.textract_client.start_document_text_detection(
                DocumentLocation={
                    'S3Object': {
                        'Bucket': settings.AWS_S3_BUCKET,
                        'Name': s3_key
                    }
                }
            )
            
            job_id = response['JobId']
            logger.info(f"Textract async job started: {job_id}")
            
            # Wait for job completion
            text_content = self._wait_for_job_completion(job_id)
            
            # Clean up S3 object
            try:
                self.s3_client.delete_object(Bucket=settings.AWS_S3_BUCKET, Key=s3_key)
                logger.info(f"Cleaned up S3 object: {s3_key}")
            except Exception as e:
                logger.warning(f"Failed to clean up S3 object: {str(e)}")
            
            return text_content
            
        except Exception as e:
            error_msg = f"Asynchronous text extraction failed: {str(e)}"
            logger.error(error_msg)
            raise ProcessingError(error_msg)
    
    def _wait_for_job_completion(self, job_id: str, max_wait_time: int = 300) -> str:
        """Wait for Textract job completion and return extracted text."""
        start_time = time.time()
        
        while time.time() - start_time < max_wait_time:
            response = self.textract_client.get_document_text_detection(JobId=job_id)
            status = response['JobStatus']
            
            if status == 'SUCCEEDED':
                # Extract text from all pages
                text_content = []
                
                # Get results from first page
                for block in response.get('Blocks', []):
                    if block['BlockType'] == 'LINE':
                        text_content.append(block['Text'])
                
                # Check for additional pages
                next_token = response.get('NextToken')
                while next_token:
                    response = self.textract_client.get_document_text_detection(
                        JobId=job_id,
                        NextToken=next_token
                    )
                    
                    for block in response.get('Blocks', []):
                        if block['BlockType'] == 'LINE':
                            text_content.append(block['Text'])
                    
                    next_token = response.get('NextToken')
                
                extracted_text = '\n'.join(text_content)
                logger.info(f"Async text extraction completed. Text length: {len(extracted_text)}")
                return extracted_text
                
            elif status == 'FAILED':
                error_msg = f"Textract job failed: {response.get('StatusMessage', 'Unknown error')}"
                logger.error(error_msg)
                raise ProcessingError(error_msg)
            
            # Wait before checking again
            time.sleep(5)
        
        raise ProcessingError(f"Textract job timeout after {max_wait_time} seconds")
    
    def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract metadata from document using AWS Textract with advanced analysis.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary containing document metadata
            
        Raises:
            ProcessingError: If metadata extraction fails
        """
        try:
            logger.info(f"Starting Textract metadata extraction for: {file_path}")
            
            metadata = {
                'file_size': self.get_file_size(file_path),
                'file_extension': os.path.splitext(file_path)[1].lower(),
                'processor_type': 'TextractProcessor'
            }
            
            # Perform advanced document analysis if enabled
            if settings.AWS_TEXTRACT_FEATURES:
                analysis_data = self._analyze_document_features(file_path)
                metadata.update(analysis_data)
            
            return metadata
            
        except Exception as e:
            error_msg = f"Failed to extract metadata using Textract: {str(e)}"
            logger.error(error_msg)
            raise ProcessingError(error_msg)
    
    def _analyze_document_features(self, file_path: str) -> Dict[str, Any]:
        """Analyze document features like forms, tables, etc."""
        try:
            with open(file_path, 'rb') as file:
                document_bytes = file.read()
            
            # Check file size for sync vs async
            if len(document_bytes) <= 5 * 1024 * 1024:  # 5MB limit
                response = self.textract_client.analyze_document(
                    Document={'Bytes': document_bytes},
                    FeatureTypes=settings.AWS_TEXTRACT_FEATURES
                )
                
                return self._parse_analysis_response(response)
            else:
                # For larger files, use async processing
                logger.warning("Large file detected, skipping advanced analysis for metadata")
                return {}
                
        except Exception as e:
            logger.warning(f"Feature analysis failed: {str(e)}")
            return {}
    
    def _parse_analysis_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Textract analysis response to extract structured metadata."""
        analysis_data = {
            'total_blocks': len(response.get('Blocks', [])),
            'page_count': 0,
            'tables_count': 0,
            'forms_count': 0,
            'key_value_pairs': [],
            'tables': [],
            'confidence_scores': []
        }
        
        blocks = response.get('Blocks', [])
        
        for block in blocks:
            block_type = block.get('BlockType')
            confidence = block.get('Confidence', 0)
            
            analysis_data['confidence_scores'].append(confidence)
            
            if block_type == 'PAGE':
                analysis_data['page_count'] += 1
            elif block_type == 'TABLE':
                analysis_data['tables_count'] += 1
                # Extract table information
                table_info = {
                    'id': block.get('Id'),
                    'confidence': confidence,
                    'row_count': len([r for r in block.get('Relationships', []) if r.get('Type') == 'CHILD']),
                    'geometry': block.get('Geometry', {})
                }
                analysis_data['tables'].append(table_info)
            elif block_type == 'KEY_VALUE_SET':
                analysis_data['forms_count'] += 1
                # Extract form field information
                if block.get('EntityTypes') and 'KEY' in block.get('EntityTypes'):
                    key_info = {
                        'id': block.get('Id'),
                        'confidence': confidence,
                        'geometry': block.get('Geometry', {})
                    }
                    analysis_data['key_value_pairs'].append(key_info)
        
        # Calculate average confidence
        if analysis_data['confidence_scores']:
            analysis_data['average_confidence'] = sum(analysis_data['confidence_scores']) / len(analysis_data['confidence_scores'])
        else:
            analysis_data['average_confidence'] = 0
        
        return analysis_data
    
    def extract_tables(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Extract tables from document using Textract.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            List of extracted tables with their data
        """
        try:
            logger.info(f"Extracting tables from: {file_path}")
            
            with open(file_path, 'rb') as file:
                document_bytes = file.read()
            
            if len(document_bytes) > 5 * 1024 * 1024:
                logger.warning("File too large for table extraction, using async method")
                return []
            
            response = self.textract_client.analyze_document(
                Document={'Bytes': document_bytes},
                FeatureTypes=['TABLES']
            )
            
            return self._extract_tables_from_response(response)
            
        except Exception as e:
            logger.error(f"Table extraction failed: {str(e)}")
            return []
    
    def _extract_tables_from_response(self, response: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract table data from Textract response."""
        tables = []
        blocks = response.get('Blocks', [])
        
        # Create mappings
        block_map = {block['Id']: block for block in blocks}
        
        for block in blocks:
            if block['BlockType'] == 'TABLE':
                table_data = self._parse_table_block(block, block_map)
                tables.append(table_data)
        
        return tables
    
    def _parse_table_block(self, table_block: Dict[str, Any], block_map: Dict[str, Any]) -> Dict[str, Any]:
        """Parse individual table block."""
        table = {
            'id': table_block['Id'],
            'confidence': table_block.get('Confidence', 0),
            'rows': [],
            'cell_count': 0
        }
        
        # Get table cells
        relationships = table_block.get('Relationships', [])
        for relationship in relationships:
            if relationship['Type'] == 'CHILD':
                cell_ids = relationship['Ids']
                cells = []
                
                for cell_id in cell_ids:
                    if cell_id in block_map:
                        cell_block = block_map[cell_id]
                        if cell_block['BlockType'] == 'CELL':
                            cell_data = self._parse_cell_block(cell_block, block_map)
                            cells.append(cell_data)
                
                # Organize cells into rows
                table['rows'] = self._organize_cells_into_rows(cells)
                table['cell_count'] = len(cells)
        
        return table
    
    def _parse_cell_block(self, cell_block: Dict[str, Any], block_map: Dict[str, Any]) -> Dict[str, Any]:
        """Parse individual cell block."""
        cell = {
            'row_index': cell_block.get('RowIndex', 0),
            'column_index': cell_block.get('ColumnIndex', 0),
            'text': '',
            'confidence': cell_block.get('Confidence', 0)
        }
        
        # Get cell text
        relationships = cell_block.get('Relationships', [])
        for relationship in relationships:
            if relationship['Type'] == 'CHILD':
                word_ids = relationship['Ids']
                words = []
                
                for word_id in word_ids:
                    if word_id in block_map:
                        word_block = block_map[word_id]
                        if word_block['BlockType'] == 'WORD':
                            words.append(word_block.get('Text', ''))
                
                cell['text'] = ' '.join(words)
        
        return cell
    
    def _organize_cells_into_rows(self, cells: List[Dict[str, Any]]) -> List[List[str]]:
        """Organize cells into row structure."""
        if not cells:
            return []
        
        # Sort cells by row and column
        cells.sort(key=lambda x: (x['row_index'], x['column_index']))
        
        # Group by rows
        rows = []
        current_row = []
        current_row_index = cells[0]['row_index'] if cells else 0
        
        for cell in cells:
            if cell['row_index'] != current_row_index:
                rows.append(current_row)
                current_row = []
                current_row_index = cell['row_index']
            
            current_row.append(cell['text'])
        
        if current_row:
            rows.append(current_row)
        
        return rows
    
    def extract_forms(self, file_path: str) -> Dict[str, Any]:
        """
        Extract form fields from document using Textract.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Dictionary of extracted form fields
        """
        try:
            logger.info(f"Extracting forms from: {file_path}")
            
            with open(file_path, 'rb') as file:
                document_bytes = file.read()
            
            if len(document_bytes) > 5 * 1024 * 1024:
                logger.warning("File too large for form extraction")
                return {}
            
            response = self.textract_client.analyze_document(
                Document={'Bytes': document_bytes},
                FeatureTypes=['FORMS']
            )
            
            return self._extract_forms_from_response(response)
            
        except Exception as e:
            logger.error(f"Form extraction failed: {str(e)}")
            return {}
    
    def _extract_forms_from_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """Extract form data from Textract response."""
        form_data = {}
        blocks = response.get('Blocks', [])
        
        # Create mappings
        block_map = {block['Id']: block for block in blocks}
        
        # Find key-value pairs
        for block in blocks:
            if block['BlockType'] == 'KEY_VALUE_SET':
                entity_types = block.get('EntityTypes', [])
                
                if 'KEY' in entity_types:
                    key_text = self._get_text_from_block(block, block_map)
                    value_text = self._get_value_for_key(block, block_map)
                    
                    if key_text and value_text:
                        form_data[key_text] = value_text
        
        return form_data
    
    def _get_text_from_block(self, block: Dict[str, Any], block_map: Dict[str, Any]) -> str:
        """Get text content from a block."""
        text_parts = []
        relationships = block.get('Relationships', [])
        
        for relationship in relationships:
            if relationship['Type'] == 'CHILD':
                child_ids = relationship['Ids']
                
                for child_id in child_ids:
                    if child_id in block_map:
                        child_block = block_map[child_id]
                        if child_block['BlockType'] == 'WORD':
                            text_parts.append(child_block.get('Text', ''))
        
        return ' '.join(text_parts)
    
    def _get_value_for_key(self, key_block: Dict[str, Any], block_map: Dict[str, Any]) -> str:
        """Get value text for a key block."""
        relationships = key_block.get('Relationships', [])
        
        for relationship in relationships:
            if relationship['Type'] == 'VALUE':
                value_ids = relationship['Ids']
                
                for value_id in value_ids:
                    if value_id in block_map:
                        value_block = block_map[value_id]
                        return self._get_text_from_block(value_block, block_map)
        
        return ''
    
    def test_connection(self) -> bool:
        """
        Test AWS Textract connection.
        
        Returns:
            True if connection is successful, False otherwise
        """
        try:
            # Try to list available operations (minimal API call)
            self.textract_client.list_adapters()
            logger.info("Textract connection test successful")
            return True
        except Exception as e:
            logger.error(f"Textract connection test failed: {str(e)}")
            return False