"""
Session state optimization utilities for handling large documents efficiently.
"""
import pickle
import hashlib
import os
import tempfile
import threading
from typing import Any, Dict, Optional, Set
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

import streamlit as st

from config.settings import settings
from utils.logging_config import get_logger
from models.document_models import ProcessedDocument

logger = get_logger(__name__)


@dataclass
class SessionData:
    """Optimized session data storage."""
    key: str
    data: Any
    size_bytes: int
    last_accessed: datetime
    access_count: int = 0
    is_large: bool = False
    disk_path: Optional[str] = None


class SessionStateOptimizer:
    """
    Optimizes Streamlit session state for large documents by:
    1. Moving large objects to disk storage
    2. Implementing lazy loading
    3. Managing memory usage
    4. Providing efficient serialization
    """
    
    def __init__(self, 
                 max_memory_size: int = 50 * 1024 * 1024,  # 50MB
                 large_object_threshold: int = 5 * 1024 * 1024,  # 5MB
                 temp_dir: str = None):
        """
        Initialize session state optimizer.
        
        Args:
            max_memory_size: Maximum memory to use for session data.
            large_object_threshold: Size threshold for moving objects to disk.
            temp_dir: Temporary directory for disk storage.
        """
        self.max_memory_size = max_memory_size
        self.large_object_threshold = large_object_threshold
        self.temp_dir = temp_dir or os.path.join(settings.CACHE_DIR, 'session_data')
        
        # Create temp directory
        os.makedirs(self.temp_dir, exist_ok=True)
        
        # Track session data
        self.session_data: Dict[str, SessionData] = {}
        self.memory_usage = 0
        self.lock = threading.Lock()
        
        # Track large objects that have been moved to disk
        self.disk_objects: Set[str] = set()
        
        logger.info(f"SessionStateOptimizer initialized with temp_dir: {self.temp_dir}")
    
    def optimize_session_state(self, session_id: str = None) -> Dict[str, Any]:
        """
        Optimize current session state by moving large objects to disk.
        
        Args:
            session_id: Optional session ID for tracking.
            
        Returns:
            Optimization statistics.
        """
        if not hasattr(st, 'session_state'):
            return {"message": "No session state available"}
        
        session_id = session_id or st.session_state.get('session_id', 'default')
        
        with self.lock:
            stats = {
                "session_id": session_id,
                "objects_processed": 0,
                "objects_moved_to_disk": 0,
                "memory_saved": 0,
                "total_memory_usage": 0,
                "optimization_time": datetime.now().isoformat()
            }
            
            # Analyze session state objects
            for key, value in st.session_state.items():
                try:
                    # Calculate object size
                    obj_size = self._calculate_object_size(value)
                    stats["objects_processed"] += 1
                    stats["total_memory_usage"] += obj_size
                    
                    # Check if object should be moved to disk
                    if obj_size > self.large_object_threshold:
                        if self._move_to_disk(key, value, session_id):
                            stats["objects_moved_to_disk"] += 1
                            stats["memory_saved"] += obj_size
                            
                            # Replace with placeholder
                            st.session_state[key] = self._create_placeholder(key, obj_size)
                    
                    # Track session data
                    self.session_data[key] = SessionData(
                        key=key,
                        data=value if obj_size <= self.large_object_threshold else None,
                        size_bytes=obj_size,
                        last_accessed=datetime.now(),
                        is_large=obj_size > self.large_object_threshold,
                        disk_path=self._get_disk_path(key, session_id) if obj_size > self.large_object_threshold else None
                    )
                    
                except Exception as e:
                    logger.warning(f"Failed to optimize session object '{key}': {str(e)}")
            
            # Update memory usage
            self.memory_usage = sum(
                data.size_bytes for data in self.session_data.values() 
                if not data.is_large
            )
            
            logger.info(f"Session optimization completed: {stats}")
            return stats
    
    def get_optimized_object(self, key: str, session_id: str = None) -> Any:
        """
        Get object from optimized storage (memory or disk).
        
        Args:
            key: Object key.
            session_id: Session ID.
            
        Returns:
            Object data or None if not found.
        """
        session_id = session_id or st.session_state.get('session_id', 'default')
        
        with self.lock:
            if key in self.session_data:
                session_data = self.session_data[key]
                session_data.access_count += 1
                session_data.last_accessed = datetime.now()
                
                if session_data.is_large and session_data.disk_path:
                    # Load from disk
                    return self._load_from_disk(session_data.disk_path)
                else:
                    # Return from memory
                    return session_data.data
            
            # Fallback to session state
            return st.session_state.get(key)
    
    def set_optimized_object(self, key: str, value: Any, session_id: str = None):
        """
        Set object in optimized storage.
        
        Args:
            key: Object key.
            value: Object value.
            session_id: Session ID.
        """
        session_id = session_id or st.session_state.get('session_id', 'default')
        
        with self.lock:
            obj_size = self._calculate_object_size(value)
            
            if obj_size > self.large_object_threshold:
                # Move to disk
                if self._move_to_disk(key, value, session_id):
                    # Store placeholder in session state
                    st.session_state[key] = self._create_placeholder(key, obj_size)
                    
                    # Track in session data
                    self.session_data[key] = SessionData(
                        key=key,
                        data=None,
                        size_bytes=obj_size,
                        last_accessed=datetime.now(),
                        is_large=True,
                        disk_path=self._get_disk_path(key, session_id)
                    )
                else:
                    # Fallback to session state
                    st.session_state[key] = value
            else:
                # Store in session state normally
                st.session_state[key] = value
                
                # Track in session data
                self.session_data[key] = SessionData(
                    key=key,
                    data=value,
                    size_bytes=obj_size,
                    last_accessed=datetime.now(),
                    is_large=False
                )
    
    def optimize_document_storage(self, document: ProcessedDocument, session_id: str = None) -> bool:
        """
        Optimize storage of a ProcessedDocument by chunking large content.
        
        Args:
            document: Document to optimize.
            session_id: Session ID.
            
        Returns:
            True if optimization was applied.
        """
        session_id = session_id or st.session_state.get('session_id', 'default')
        
        # Check if document content is large
        content_size = len(document.content.encode('utf-8'))
        
        if content_size > self.large_object_threshold:
            try:
                # Create optimized document with chunked content
                optimized_doc = self._create_optimized_document(document, session_id)
                
                # Store optimized version
                self.set_optimized_object('processed_document', optimized_doc, session_id)
                
                logger.info(f"Document optimized: {document.filename} ({content_size} bytes)")
                return True
                
            except Exception as e:
                logger.error(f"Failed to optimize document: {str(e)}")
                return False
        
        return False
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get session optimization statistics."""
        with self.lock:
            total_objects = len(self.session_data)
            disk_objects = sum(1 for data in self.session_data.values() if data.is_large)
            memory_objects = total_objects - disk_objects
            
            total_size = sum(data.size_bytes for data in self.session_data.values())
            disk_size = sum(data.size_bytes for data in self.session_data.values() if data.is_large)
            memory_size = total_size - disk_size
            
            return {
                "total_objects": total_objects,
                "memory_objects": memory_objects,
                "disk_objects": disk_objects,
                "total_size_mb": total_size / (1024 * 1024),
                "memory_size_mb": memory_size / (1024 * 1024),
                "disk_size_mb": disk_size / (1024 * 1024),
                "memory_usage_percent": (memory_size / self.max_memory_size) * 100 if self.max_memory_size > 0 else 0,
                "optimization_active": disk_objects > 0
            }
    
    def cleanup_session(self, session_id: str = None, max_age_hours: int = 24):
        """
        Clean up old session data.
        
        Args:
            session_id: Specific session to clean, or None for all.
            max_age_hours: Maximum age of session data to keep.
        """
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        with self.lock:
            keys_to_remove = []
            
            for key, data in self.session_data.items():
                if data.last_accessed < cutoff_time:
                    keys_to_remove.append(key)
                    
                    # Remove disk file if exists
                    if data.disk_path and os.path.exists(data.disk_path):
                        try:
                            os.remove(data.disk_path)
                        except Exception as e:
                            logger.warning(f"Failed to remove disk file {data.disk_path}: {str(e)}")
            
            # Remove from tracking
            for key in keys_to_remove:
                del self.session_data[key]
            
            logger.info(f"Cleaned up {len(keys_to_remove)} old session objects")
    
    def _calculate_object_size(self, obj: Any) -> int:
        """Calculate approximate size of object in bytes."""
        try:
            return len(pickle.dumps(obj))
        except Exception:
            # Fallback estimation
            if isinstance(obj, str):
                return len(obj.encode('utf-8'))
            elif isinstance(obj, (list, tuple)):
                return sum(self._calculate_object_size(item) for item in obj)
            elif isinstance(obj, dict):
                return sum(self._calculate_object_size(k) + self._calculate_object_size(v) 
                          for k, v in obj.items())
            else:
                return 1024  # Default estimate
    
    def _move_to_disk(self, key: str, value: Any, session_id: str) -> bool:
        """Move object to disk storage."""
        try:
            disk_path = self._get_disk_path(key, session_id)
            
            with open(disk_path, 'wb') as f:
                pickle.dump(value, f)
            
            self.disk_objects.add(key)
            logger.debug(f"Moved object '{key}' to disk: {disk_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to move object '{key}' to disk: {str(e)}")
            return False
    
    def _load_from_disk(self, disk_path: str) -> Any:
        """Load object from disk storage."""
        try:
            if os.path.exists(disk_path):
                with open(disk_path, 'rb') as f:
                    return pickle.load(f)
            else:
                logger.warning(f"Disk file not found: {disk_path}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to load from disk {disk_path}: {str(e)}")
            return None
    
    def _get_disk_path(self, key: str, session_id: str) -> str:
        """Get disk path for object."""
        # Create safe filename
        safe_key = hashlib.md5(f"{session_id}_{key}".encode()).hexdigest()
        return os.path.join(self.temp_dir, f"{safe_key}.pkl")
    
    def _create_placeholder(self, key: str, size: int) -> Dict[str, Any]:
        """Create placeholder for disk-stored object."""
        return {
            "_optimized_placeholder": True,
            "key": key,
            "size_bytes": size,
            "message": f"Large object ({size // (1024*1024)}MB) stored on disk for performance"
        }
    
    def _create_optimized_document(self, document: ProcessedDocument, session_id: str) -> ProcessedDocument:
        """Create optimized version of document with chunked content."""
        # Store full content on disk
        content_key = f"document_content_{document.filename}"
        self._move_to_disk(content_key, document.content, session_id)
        
        # Create document with truncated content for memory
        preview_content = document.content[:1000] + "..." if len(document.content) > 1000 else document.content
        
        # Create new document with optimized content
        optimized_doc = ProcessedDocument(
            filename=document.filename,
            file_type=document.file_type,
            content=preview_content,
            metadata={
                **document.metadata,
                "_optimized": True,
                "_full_content_key": content_key,
                "_original_size": len(document.content)
            },
            word_count=document.word_count,
            page_count=document.page_count,
            upload_timestamp=document.upload_timestamp,
            processing_status=document.processing_status
        )
        
        return optimized_doc
    
    def get_full_document_content(self, document: ProcessedDocument, session_id: str = None) -> str:
        """Get full content of optimized document."""
        session_id = session_id or st.session_state.get('session_id', 'default')
        
        if document.metadata.get('_optimized') and '_full_content_key' in document.metadata:
            content_key = document.metadata['_full_content_key']
            disk_path = self._get_disk_path(content_key, session_id)
            full_content = self._load_from_disk(disk_path)
            return full_content if full_content is not None else document.content
        
        return document.content
    
    def cleanup(self):
        """Clean up optimizer resources."""
        with self.lock:
            # Remove all disk files
            for key, data in self.session_data.items():
                if data.disk_path and os.path.exists(data.disk_path):
                    try:
                        os.remove(data.disk_path)
                    except Exception as e:
                        logger.warning(f"Failed to remove disk file {data.disk_path}: {str(e)}")
            
            self.session_data.clear()
            self.disk_objects.clear()
        
        logger.info("SessionStateOptimizer cleaned up")


# Global session optimizer instance
session_optimizer = SessionStateOptimizer()