from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class User(BaseModel):
    """User model"""
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    total_downloads: int = 0
    last_download_at: Optional[datetime] = None


class Download(BaseModel):
    """Download record model"""
    id: Optional[int] = None
    user_id: int
    url: str
    platform: str
    title: str
    download_type: str  # 'video' or 'audio'
    quality: Optional[str] = None  # For video downloads
    file_size_mb: float = 0.0
    duration_seconds: int = 0
    status: str = 'pending'  # pending, downloading, processing, completed, failed
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
