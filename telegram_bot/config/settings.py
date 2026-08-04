from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Telegram Bot Configuration
    bot_token: str = ""
    
    # MongoDB (fallback for token if bot_token env is empty)
    mongo_url: str = ""
    mongo_db_name: str = ""
    
    # Bot Settings
    max_file_size_mb: int = 2000
    max_concurrent_downloads: int = 3
    download_timeout_seconds: int = 600
    cleanup_interval_minutes: int = 30
    
    # Cache Settings
    cache_ttl_seconds: int = 3600
    cache_max_size: int = 100
    
    # Database
    db_path: str = "./telegram_bot.db"
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "./logs/bot.log"
    
    # Temp Directory
    temp_dir: str = "./temp"
    
    @property
    def temp_path(self) -> Path:
        return Path(self.temp_dir)
    
    @property
    def logs_path(self) -> Path:
        return Path(self.log_file).parent
    
    @property
    def db_file_path(self) -> Path:
        return Path(self.db_path)


# Global settings instance
settings = Settings()
