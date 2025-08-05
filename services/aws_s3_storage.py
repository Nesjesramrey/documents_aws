"""
Amazon S3 storage service for document management in AWS IDP pipeline.
"""
import os
import json
import time
from typing import Dict, Any, List, Optional, IO
from dataclasses import dataclass
from datetime import datetime, timedelta
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from config.settings import settings
from utils.error_handler import ErrorHandler
from utils.logging_config import get_logger


logger = get_logger(__name__)


@dataclass
class S3Object:
    """Represents an S3 object."""
    key: str
    bucket: str
    size: int
    last_modified: datetime
    etag: str
    storage_class: str = 'STANDARD'
    metadata: Dict[str, str] = None


@dataclass
class S3UploadResult:
    """Result of S3 upload operation."""
    success: bool
    bucket: str
    key: str
    size: int
    etag: str
    upload_time: float
    url: Optional[str] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = None


class S3StorageService:
    """Service for Amazon S3 document storage and management."""
    
    def __init__(self, bucket_name: Optional[str] = None):
        """
        Initialize S3 storage service.
        
        Args:
            bucket_name: S3 bucket name. If None, uses settings.
        """
        self.bucket_name = bucket_name or settings.AWS_S3_BUCKET
        self._s3_client = None
        self._s3_resource = None
        self.error_handler = ErrorHandler()
        
        if not self.bucket_name:
            logger.warning("No S3 bucket configured. Some operations will not be available.")
        
        logger.info(f"S3StorageService initialized for bucket: {self.bucket_name}")
    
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
                error_msg = f"Failed to initialize S3 client: {str(e)}"
                logger.error(error_msg)
                raise Exception(error_msg) from e
        
        return self._s3_client
    
    @property
    def s3_resource(self):
        """Lazy initialization of S3 resource."""
        if self._s3_resource is None:
            try:
                self._s3_resource = boto3.resource(
                    's3',
                    region_name=settings.AWS_REGION,
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None
                )
                logger.info(f"S3 resource initialized for region: {settings.AWS_REGION}")
            except Exception as e:
                error_msg = f"Failed to initialize S3 resource: {str(e)}"
                logger.error(error_msg)
                raise Exception(error_msg) from e
        
        return self._s3_resource
    
    def upload_file(
        self, 
        file_path: str, 
        key: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        storage_class: str = 'STANDARD'
    ) -> S3UploadResult:
        """
        Upload file to S3.
        
        Args:
            file_path: Local file path to upload.
            key: S3 object key. If None, uses filename.
            metadata: Optional metadata for the object.
            storage_class: S3 storage class.
            
        Returns:
            S3UploadResult with upload details.
        """
        start_time = time.time()
        
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            if not os.path.exists(file_path):
                raise Exception(f"File not found: {file_path}")
            
            # Generate key if not provided
            if key is None:
                key = f"documents/{os.path.basename(file_path)}-{int(time.time())}"
            
            # Get file size
            file_size = os.path.getsize(file_path)
            
            logger.info(f"Uploading file to S3: {file_path} -> s3://{self.bucket_name}/{key}")
            
            # Prepare extra args
            extra_args = {'StorageClass': storage_class}
            if metadata:
                extra_args['Metadata'] = metadata
            
            # Upload file
            self.s3_client.upload_file(
                file_path,
                self.bucket_name,
                key,
                ExtraArgs=extra_args
            )
            
            upload_time = time.time() - start_time
            
            # Get object info for ETag
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            etag = response.get('ETag', '').strip('"')
            
            # Generate URL
            url = self.generate_presigned_url(key, expiration=3600)
            
            result = S3UploadResult(
                success=True,
                bucket=self.bucket_name,
                key=key,
                size=file_size,
                etag=etag,
                upload_time=upload_time,
                url=url,
                metadata={
                    'original_filename': os.path.basename(file_path),
                    'upload_timestamp': datetime.now().isoformat(),
                    'storage_class': storage_class
                }
            )
            
            logger.info(f"File uploaded successfully in {upload_time:.2f}s. Size: {file_size} bytes")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS S3 upload error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            
            return S3UploadResult(
                success=False,
                bucket=self.bucket_name or '',
                key=key or '',
                size=0,
                etag='',
                upload_time=time.time() - start_time,
                error=error_msg
            )
        except Exception as e:
            error_msg = f"File upload failed: {str(e)}"
            logger.error(error_msg)
            
            return S3UploadResult(
                success=False,
                bucket=self.bucket_name or '',
                key=key or '',
                size=0,
                etag='',
                upload_time=time.time() - start_time,
                error=error_msg
            )
    
    def upload_file_object(
        self, 
        file_obj: IO, 
        key: str,
        metadata: Optional[Dict[str, str]] = None,
        storage_class: str = 'STANDARD'
    ) -> S3UploadResult:
        """
        Upload file object to S3.
        
        Args:
            file_obj: File-like object to upload.
            key: S3 object key.
            metadata: Optional metadata for the object.
            storage_class: S3 storage class.
            
        Returns:
            S3UploadResult with upload details.
        """
        start_time = time.time()
        
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            logger.info(f"Uploading file object to S3: s3://{self.bucket_name}/{key}")
            
            # Prepare extra args
            extra_args = {'StorageClass': storage_class}
            if metadata:
                extra_args['Metadata'] = metadata
            
            # Get file size if possible
            file_size = 0
            try:
                current_pos = file_obj.tell()
                file_obj.seek(0, 2)  # Seek to end
                file_size = file_obj.tell()
                file_obj.seek(current_pos)  # Return to original position
            except (OSError, AttributeError):
                logger.warning("Could not determine file object size")
            
            # Upload file object
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                key,
                ExtraArgs=extra_args
            )
            
            upload_time = time.time() - start_time
            
            # Get object info for ETag
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            etag = response.get('ETag', '').strip('"')
            actual_size = response.get('ContentLength', file_size)
            
            # Generate URL
            url = self.generate_presigned_url(key, expiration=3600)
            
            result = S3UploadResult(
                success=True,
                bucket=self.bucket_name,
                key=key,
                size=actual_size,
                etag=etag,
                upload_time=upload_time,
                url=url,
                metadata={
                    'upload_timestamp': datetime.now().isoformat(),
                    'storage_class': storage_class
                }
            )
            
            logger.info(f"File object uploaded successfully in {upload_time:.2f}s. Size: {actual_size} bytes")
            return result
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_msg = f"AWS S3 upload error ({error_code}): {e.response['Error']['Message']}"
            logger.error(error_msg)
            
            return S3UploadResult(
                success=False,
                bucket=self.bucket_name or '',
                key=key,
                size=0,
                etag='',
                upload_time=time.time() - start_time,
                error=error_msg
            )
        except Exception as e:
            error_msg = f"File object upload failed: {str(e)}"
            logger.error(error_msg)
            
            return S3UploadResult(
                success=False,
                bucket=self.bucket_name or '',
                key=key,
                size=0,
                etag='',
                upload_time=time.time() - start_time,
                error=error_msg
            )
    
    def download_file(self, key: str, local_path: str) -> bool:
        """
        Download file from S3.
        
        Args:
            key: S3 object key.
            local_path: Local path to save the file.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            logger.info(f"Downloading file from S3: s3://{self.bucket_name}/{key} -> {local_path}")
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # Download file
            self.s3_client.download_file(self.bucket_name, key, local_path)
            
            logger.info(f"File downloaded successfully: {local_path}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"AWS S3 download error ({error_code}): {e.response['Error']['Message']}")
            return False
        except Exception as e:
            logger.error(f"File download failed: {str(e)}")
            return False
    
    def download_file_object(self, key: str) -> Optional[bytes]:
        """
        Download file from S3 as bytes.
        
        Args:
            key: S3 object key.
            
        Returns:
            File content as bytes, or None if failed.
        """
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            logger.info(f"Downloading file object from S3: s3://{self.bucket_name}/{key}")
            
            # Download file content
            response = self.s3_client.get_object(Bucket=self.bucket_name, Key=key)
            content = response['Body'].read()
            
            logger.info(f"File object downloaded successfully. Size: {len(content)} bytes")
            return content
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"AWS S3 download error ({error_code}): {e.response['Error']['Message']}")
            return None
        except Exception as e:
            logger.error(f"File object download failed: {str(e)}")
            return None
    
    def delete_file(self, key: str) -> bool:
        """
        Delete file from S3.
        
        Args:
            key: S3 object key.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            logger.info(f"Deleting file from S3: s3://{self.bucket_name}/{key}")
            
            # Delete object
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)
            
            logger.info(f"File deleted successfully: {key}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"AWS S3 delete error ({error_code}): {e.response['Error']['Message']}")
            return False
        except Exception as e:
            logger.error(f"File deletion failed: {str(e)}")
            return False
    
    def list_files(self, prefix: str = '', max_keys: int = 100) -> List[S3Object]:
        """
        List files in S3 bucket.
        
        Args:
            prefix: Key prefix to filter results.
            max_keys: Maximum number of keys to return.
            
        Returns:
            List of S3Object instances.
        """
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            logger.info(f"Listing files in S3 bucket: {self.bucket_name}, prefix: {prefix}")
            
            # List objects
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            objects = []
            for obj in response.get('Contents', []):
                s3_obj = S3Object(
                    key=obj['Key'],
                    bucket=self.bucket_name,
                    size=obj['Size'],
                    last_modified=obj['LastModified'],
                    etag=obj['ETag'].strip('"'),
                    storage_class=obj.get('StorageClass', 'STANDARD')
                )
                objects.append(s3_obj)
            
            logger.info(f"Found {len(objects)} objects in bucket")
            return objects
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"AWS S3 list error ({error_code}): {e.response['Error']['Message']}")
            return []
        except Exception as e:
            logger.error(f"File listing failed: {str(e)}")
            return []
    
    def file_exists(self, key: str) -> bool:
        """
        Check if file exists in S3.
        
        Args:
            key: S3 object key.
            
        Returns:
            True if file exists, False otherwise.
        """
        try:
            if not self.bucket_name:
                return False
            
            self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return True
            
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False
            logger.error(f"Error checking file existence: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error checking file existence: {str(e)}")
            return False
    
    def get_file_info(self, key: str) -> Optional[S3Object]:
        """
        Get file information from S3.
        
        Args:
            key: S3 object key.
            
        Returns:
            S3Object with file info, or None if not found.
        """
        try:
            if not self.bucket_name:
                return None
            
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            
            s3_obj = S3Object(
                key=key,
                bucket=self.bucket_name,
                size=response['ContentLength'],
                last_modified=response['LastModified'],
                etag=response['ETag'].strip('"'),
                storage_class=response.get('StorageClass', 'STANDARD'),
                metadata=response.get('Metadata', {})
            )
            
            return s3_obj
            
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.info(f"File not found: {key}")
                return None
            logger.error(f"Error getting file info: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error getting file info: {str(e)}")
            return None
    
    def generate_presigned_url(
        self, 
        key: str, 
        expiration: int = 3600,
        http_method: str = 'get_object'
    ) -> Optional[str]:
        """
        Generate presigned URL for S3 object.
        
        Args:
            key: S3 object key.
            expiration: URL expiration time in seconds.
            http_method: HTTP method for the URL.
            
        Returns:
            Presigned URL or None if failed.
        """
        try:
            if not self.bucket_name:
                return None
            
            url = self.s3_client.generate_presigned_url(
                http_method,
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=expiration
            )
            
            logger.debug(f"Generated presigned URL for {key}, expires in {expiration}s")
            return url
            
        except ClientError as e:
            logger.error(f"Error generating presigned URL: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error generating presigned URL: {str(e)}")
            return None
    
    def copy_file(self, source_key: str, dest_key: str, dest_bucket: Optional[str] = None) -> bool:
        """
        Copy file within S3.
        
        Args:
            source_key: Source object key.
            dest_key: Destination object key.
            dest_bucket: Destination bucket (same as source if None).
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            if not self.bucket_name:
                raise Exception("No S3 bucket configured")
            
            dest_bucket = dest_bucket or self.bucket_name
            
            logger.info(f"Copying file in S3: s3://{self.bucket_name}/{source_key} -> s3://{dest_bucket}/{dest_key}")
            
            # Copy object
            self.s3_client.copy_object(
                CopySource={'Bucket': self.bucket_name, 'Key': source_key},
                Bucket=dest_bucket,
                Key=dest_key
            )
            
            logger.info(f"File copied successfully")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(f"AWS S3 copy error ({error_code}): {e.response['Error']['Message']}")
            return False
        except Exception as e:
            logger.error(f"File copy failed: {str(e)}")
            return False
    
    def create_bucket(self, bucket_name: Optional[str] = None, region: Optional[str] = None) -> bool:
        """
        Create S3 bucket.
        
        Args:
            bucket_name: Bucket name (uses configured bucket if None).
            region: AWS region (uses configured region if None).
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            bucket = bucket_name or self.bucket_name
            region = region or settings.AWS_REGION
            
            if not bucket:
                raise Exception("No bucket name specified")
            
            logger.info(f"Creating S3 bucket: {bucket} in region: {region}")
            
            # Create bucket
            if region == 'us-east-1':
                # us-east-1 doesn't need LocationConstraint
                self.s3_client.create_bucket(Bucket=bucket)
            else:
                self.s3_client.create_bucket(
                    Bucket=bucket,
                    CreateBucketConfiguration={'LocationConstraint': region}
                )
            
            logger.info(f"Bucket created successfully: {bucket}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'BucketAlreadyExists':
                logger.info(f"Bucket already exists: {bucket}")
                return True
            elif error_code == 'BucketAlreadyOwnedByYou':
                logger.info(f"Bucket already owned by you: {bucket}")
                return True
            else:
                logger.error(f"AWS S3 create bucket error ({error_code}): {e.response['Error']['Message']}")
                return False
        except Exception as e:
            logger.error(f"Bucket creation failed: {str(e)}")
            return False
    
    def test_connection(self) -> bool:
        """
        Test S3 connection.
        
        Returns:
            True if connection is successful, False otherwise.
        """
        try:
            if not self.bucket_name:
                # Test by listing buckets
                self.s3_client.list_buckets()
                logger.info("S3 connection test successful (no bucket configured)")
                return True
            
            # Test by checking if bucket exists
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"S3 connection test successful for bucket: {self.bucket_name}")
            return True
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                logger.warning(f"S3 bucket not found: {self.bucket_name}")
                return False
            else:
                logger.error(f"S3 connection test failed ({error_code}): {e.response['Error']['Message']}")
                return False
        except Exception as e:
            logger.error(f"S3 connection test failed: {str(e)}")
            return False
    
    def get_bucket_info(self) -> Optional[Dict[str, Any]]:
        """
        Get bucket information.
        
        Returns:
            Dictionary with bucket info or None if failed.
        """
        try:
            if not self.bucket_name:
                return None
            
            # Get bucket location
            location_response = self.s3_client.get_bucket_location(Bucket=self.bucket_name)
            location = location_response.get('LocationConstraint') or 'us-east-1'
            
            # Get bucket versioning
            try:
                versioning_response = self.s3_client.get_bucket_versioning(Bucket=self.bucket_name)
                versioning_status = versioning_response.get('Status', 'Disabled')
            except:
                versioning_status = 'Unknown'
            
            # Get object count and size (approximation)
            objects = self.list_files(max_keys=1000)
            total_size = sum(obj.size for obj in objects)
            
            bucket_info = {
                'name': self.bucket_name,
                'region': location,
                'versioning': versioning_status,
                'object_count': len(objects),
                'total_size': total_size,
                'creation_date': None  # Not available in basic API
            }
            
            return bucket_info
            
        except Exception as e:
            logger.error(f"Error getting bucket info: {str(e)}")
            return None
    
    def cleanup_old_files(self, prefix: str = '', days_old: int = 30) -> int:
        """
        Delete files older than specified days.
        
        Args:
            prefix: Key prefix to filter files.
            days_old: Delete files older than this many days.
            
        Returns:
            Number of files deleted.
        """
        try:
            if not self.bucket_name:
                return 0
            
            cutoff_date = datetime.now() - timedelta(days=days_old)
            deleted_count = 0
            
            logger.info(f"Cleaning up files older than {days_old} days with prefix: {prefix}")
            
            # List all objects with prefix
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=prefix)
            
            objects_to_delete = []
            for page in pages:
                for obj in page.get('Contents', []):
                    if obj['LastModified'].replace(tzinfo=None) < cutoff_date:
                        objects_to_delete.append({'Key': obj['Key']})
                        
                        # Delete in batches of 1000 (S3 limit)
                        if len(objects_to_delete) >= 1000:
                            self._delete_objects_batch(objects_to_delete)
                            deleted_count += len(objects_to_delete)
                            objects_to_delete = []
            
            # Delete remaining objects
            if objects_to_delete:
                self._delete_objects_batch(objects_to_delete)
                deleted_count += len(objects_to_delete)
            
            logger.info(f"Cleanup completed. Deleted {deleted_count} files")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Cleanup failed: {str(e)}")
            return 0
    
    def _delete_objects_batch(self, objects: List[Dict[str, str]]) -> bool:
        """Delete objects in batch."""
        try:
            self.s3_client.delete_objects(
                Bucket=self.bucket_name,
                Delete={'Objects': objects}
            )
            return True
        except Exception as e:
            logger.error(f"Batch delete failed: {str(e)}")
            return False
    
    def get_service_info(self) -> Dict[str, Any]:
        """
        Get S3 service information.
        
        Returns:
            Dictionary with service information.
        """
        return {
            "service_name": "Amazon S3",
            "bucket_name": self.bucket_name,
            "region": settings.AWS_REGION,
            "features": [
                "file_upload",
                "file_download",
                "file_listing",
                "presigned_urls",
                "file_metadata",
                "batch_operations"
            ],
            "is_initialized": self._s3_client is not None,
            "bucket_configured": bool(self.bucket_name)
        }
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self._s3_client = None
        self._s3_resource = None
        logger.info("S3StorageService cleaned up")


# Global S3 storage service instance
s3_storage_service = S3StorageService()