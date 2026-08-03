from typing import Any, Optional, Dict
from cachetools import TTLCache
from config.settings import settings
from utils.logger import get_logger
import uuid

logger = get_logger(__name__)


class CacheManager:
    """
    Manages in-memory caching for metadata and session data
    """
    
    def __init__(self):
        # Cache for video metadata
        self.metadata_cache = TTLCache(
            maxsize=settings.cache_max_size,
            ttl=settings.cache_ttl_seconds
        )
        
        # Cache for download sessions (stores URL and metadata for active downloads)
        self.session_cache: Dict[str, Dict[str, Any]] = {}
        
        # User session tracking (user_id -> session_id)
        self.user_sessions: Dict[int, str] = {}
    
    def cache_metadata(self, url: str, metadata: Dict[str, Any]) -> None:
        """
        Cache video metadata
        
        Args:
            url: Video URL (used as key)
            metadata: Metadata dictionary
        """
        try:
            self.metadata_cache[url] = metadata
            logger.debug(f"Cached metadata for: {url}")
        except Exception as e:
            logger.error(f"Failed to cache metadata: {e}")
    
    def get_metadata(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Get cached metadata
        
        Args:
            url: Video URL
            
        Returns:
            Cached metadata or None
        """
        return self.metadata_cache.get(url)
    
    def create_session(self, user_id: int, url: str, metadata: Dict[str, Any]) -> str:
        """
        Create a new download session
        
        Args:
            user_id: User ID
            url: Video URL
            metadata: Video metadata
            
        Returns:
            Session ID
        """
        # Generate unique session ID
        session_id = str(uuid.uuid4())[:8]
        
        # Store session data
        self.session_cache[session_id] = {
            'user_id': user_id,
            'url': url,
            'metadata': metadata
        }
        
        # Track user's current session
        self.user_sessions[user_id] = session_id
        
        logger.info(f"Created session {session_id} for user {user_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session data
        
        Args:
            session_id: Session ID
            
        Returns:
            Session data or None
        """
        return self.session_cache.get(session_id)
    
    def get_user_session(self, user_id: int) -> Optional[str]:
        """
        Get user's current session ID
        
        Args:
            user_id: User ID
            
        Returns:
            Session ID or None
        """
        return self.user_sessions.get(user_id)
    
    def clear_session(self, session_id: str) -> None:
        """
        Clear a session
        
        Args:
            session_id: Session ID to clear
        """
        if session_id in self.session_cache:
            # Remove from user sessions tracking
            user_id = self.session_cache[session_id].get('user_id')
            if user_id and self.user_sessions.get(user_id) == session_id:
                del self.user_sessions[user_id]
            
            # Remove session
            del self.session_cache[session_id]
            logger.info(f"Cleared session: {session_id}")
    
    def clear_user_session(self, user_id: int) -> None:
        """
        Clear user's current session
        
        Args:
            user_id: User ID
        """
        session_id = self.user_sessions.get(user_id)
        if session_id:
            self.clear_session(session_id)
    
    def clear_all(self) -> None:
        """Clear all caches"""
        self.metadata_cache.clear()
        self.session_cache.clear()
        self.user_sessions.clear()
        logger.info("All caches cleared")


# Global instance
cache_manager = CacheManager()
