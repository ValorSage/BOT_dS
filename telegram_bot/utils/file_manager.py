import aiofiles
import asyncio
from pathlib import Path
from typing import Optional, List
import shutil
from datetime import datetime, timedelta
from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


class FileManager:
    """
    Manages temporary files and cleanup operations
    """
    
    def __init__(self):
        self.temp_dir = settings.temp_path
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def create_user_temp_dir(self, user_id: int) -> Path:
        """
        Create a temporary directory for a specific user
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            Path to user's temp directory
        """
        user_dir = self.temp_dir / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        return user_dir
    
    def create_download_dir(self, user_id: int, session_id: str) -> Path:
        """
        Create a directory for a specific download session
        
        Args:
            user_id: Telegram user ID
            session_id: Unique session identifier
            
        Returns:
            Path to download directory
        """
        download_dir = self.temp_dir / str(user_id) / session_id
        download_dir.mkdir(parents=True, exist_ok=True)
        return download_dir
    
    async def cleanup_user_files(self, user_id: int, session_id: Optional[str] = None) -> None:
        """
        Clean up files for a specific user or session
        
        Args:
            user_id: Telegram user ID
            session_id: Optional session ID. If provided, only that session is cleaned
        """
        try:
            if session_id:
                # Clean specific session
                session_dir = self.temp_dir / str(user_id) / session_id
                if session_dir.exists():
                    await asyncio.to_thread(shutil.rmtree, session_dir)
                    logger.info(f"Cleaned up session {session_id} for user {user_id}")
            else:
                # Clean all user files
                user_dir = self.temp_dir / str(user_id)
                if user_dir.exists():
                    await asyncio.to_thread(shutil.rmtree, user_dir)
                    logger.info(f"Cleaned up all files for user {user_id}")
        except Exception as e:
            logger.error(f"Error cleaning up files: {e}")
    
    async def cleanup_old_files(self, max_age_minutes: int = 30) -> None:
        """
        Clean up files older than specified age
        
        Args:
            max_age_minutes: Maximum age in minutes
        """
        try:
            cutoff_time = datetime.now() - timedelta(minutes=max_age_minutes)
            
            for user_dir in self.temp_dir.iterdir():
                if not user_dir.is_dir():
                    continue
                
                # Check each session directory
                for session_dir in user_dir.iterdir():
                    if not session_dir.is_dir():
                        continue
                    
                    # Get directory modification time
                    mod_time = datetime.fromtimestamp(session_dir.stat().st_mtime)
                    
                    if mod_time < cutoff_time:
                        await asyncio.to_thread(shutil.rmtree, session_dir)
                        logger.info(f"Cleaned up old session: {session_dir}")
                
                # Remove empty user directories
                if not any(user_dir.iterdir()):
                    await asyncio.to_thread(user_dir.rmdir)
                    logger.info(f"Removed empty user directory: {user_dir}")
        
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def get_file_size_mb(self, file_path: Path) -> float:
        """
        Get file size in megabytes
        
        Args:
            file_path: Path to file
            
        Returns:
            File size in MB
        """
        if file_path.exists():
            return file_path.stat().st_size / (1024 * 1024)
        return 0.0
    
    async def list_files_in_dir(self, directory: Path) -> List[Path]:
        """
        List all files in a directory
        
        Args:
            directory: Directory path
            
        Returns:
            List of file paths
        """
        if not directory.exists():
            return []
        
        return [f for f in directory.iterdir() if f.is_file()]


# Global instance
file_manager = FileManager()
