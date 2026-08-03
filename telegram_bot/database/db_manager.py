import aiosqlite
from pathlib import Path
from typing import Optional, List
from datetime import datetime
from config.settings import settings
from database.models import User, Download
from utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """
    Manages SQLite database operations
    """
    
    def __init__(self):
        self.db_path = settings.db_file_path
        self._initialized = False
    
    async def initialize(self):
        """Initialize database and create tables"""
        if self._initialized:
            return
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Create users table
                await db.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        username TEXT,
                        first_name TEXT,
                        last_name TEXT,
                        created_at TEXT NOT NULL,
                        total_downloads INTEGER DEFAULT 0,
                        last_download_at TEXT
                    )
                """)
                
                # Create downloads table
                await db.execute("""
                    CREATE TABLE IF NOT EXISTS downloads (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        url TEXT NOT NULL,
                        platform TEXT NOT NULL,
                        title TEXT NOT NULL,
                        download_type TEXT NOT NULL,
                        quality TEXT,
                        file_size_mb REAL DEFAULT 0.0,
                        duration_seconds INTEGER DEFAULT 0,
                        status TEXT NOT NULL,
                        error_message TEXT,
                        created_at TEXT NOT NULL,
                        completed_at TEXT,
                        FOREIGN KEY (user_id) REFERENCES users (user_id)
                    )
                """)
                
                # Create indexes
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_downloads_user_id 
                    ON downloads(user_id)
                """)
                
                await db.execute("""
                    CREATE INDEX IF NOT EXISTS idx_downloads_created_at 
                    ON downloads(created_at)
                """)
                
                await db.commit()
                
                self._initialized = True
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    async def add_or_update_user(self, user: User) -> None:
        """Add new user or update existing"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO users 
                    (user_id, username, first_name, last_name, created_at, total_downloads, last_download_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    user.user_id,
                    user.username,
                    user.first_name,
                    user.last_name,
                    user.created_at.isoformat(),
                    user.total_downloads,
                    user.last_download_at.isoformat() if user.last_download_at else None
                ))
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to add/update user: {e}")
    
    async def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute(
                    "SELECT * FROM users WHERE user_id = ?", (user_id,)
                ) as cursor:
                    row = await cursor.fetchone()
                    
                    if row:
                        return User(
                            user_id=row['user_id'],
                            username=row['username'],
                            first_name=row['first_name'],
                            last_name=row['last_name'],
                            created_at=datetime.fromisoformat(row['created_at']),
                            total_downloads=row['total_downloads'],
                            last_download_at=datetime.fromisoformat(row['last_download_at']) if row['last_download_at'] else None
                        )
                    return None
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    async def create_download(self, download: Download) -> Optional[int]:
        """Create new download record"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute("""
                    INSERT INTO downloads 
                    (user_id, url, platform, title, download_type, quality, 
                     file_size_mb, duration_seconds, status, error_message, created_at, completed_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    download.user_id,
                    download.url,
                    download.platform,
                    download.title,
                    download.download_type,
                    download.quality,
                    download.file_size_mb,
                    download.duration_seconds,
                    download.status,
                    download.error_message,
                    download.created_at.isoformat(),
                    download.completed_at.isoformat() if download.completed_at else None
                ))
                await db.commit()
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Failed to create download: {e}")
            return None
    
    async def update_download_status(
        self, 
        download_id: int, 
        status: str, 
        error_message: Optional[str] = None,
        completed: bool = False
    ) -> None:
        """Update download status"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                completed_at = datetime.now().isoformat() if completed else None
                
                await db.execute("""
                    UPDATE downloads 
                    SET status = ?, error_message = ?, completed_at = ?
                    WHERE id = ?
                """, (status, error_message, completed_at, download_id))
                
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to update download status: {e}")
    
    async def increment_user_downloads(self, user_id: int) -> None:
        """Increment user's total downloads"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    UPDATE users 
                    SET total_downloads = total_downloads + 1,
                        last_download_at = ?
                    WHERE user_id = ?
                """, (datetime.now().isoformat(), user_id))
                await db.commit()
        except Exception as e:
            logger.error(f"Failed to increment downloads: {e}")
    
    async def get_user_downloads(
        self, 
        user_id: int, 
        limit: int = 10
    ) -> List[Download]:
        """Get user's recent downloads"""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("""
                    SELECT * FROM downloads 
                    WHERE user_id = ? 
                    ORDER BY created_at DESC 
                    LIMIT ?
                """, (user_id, limit)) as cursor:
                    rows = await cursor.fetchall()
                    
                    downloads = []
                    for row in rows:
                        downloads.append(Download(
                            id=row['id'],
                            user_id=row['user_id'],
                            url=row['url'],
                            platform=row['platform'],
                            title=row['title'],
                            download_type=row['download_type'],
                            quality=row['quality'],
                            file_size_mb=row['file_size_mb'],
                            duration_seconds=row['duration_seconds'],
                            status=row['status'],
                            error_message=row['error_message'],
                            created_at=datetime.fromisoformat(row['created_at']),
                            completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None
                        ))
                    
                    return downloads
        except Exception as e:
            logger.error(f"Failed to get user downloads: {e}")
            return []
    
    async def close(self):
        """Close database connection"""
        # aiosqlite connections are automatically closed
        pass


# Global instance
db_manager = DatabaseManager()
