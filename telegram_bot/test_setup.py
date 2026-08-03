#!/usr/bin/env python3
"""
Quick test script to verify bot setup
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.settings import settings
from utils.logger import setup_logger, get_logger
import asyncio
from database.db_manager import db_manager

setup_logger()
logger = get_logger(__name__)


async def test_setup():
    """
    Test basic setup
    """
    print("="*50)
    print("Testing Bot Setup")
    print("="*50)
    print()
    
    # Check bot token
    print("1. Checking Bot Token...")
    if settings.bot_token:
        print(f"   ✅ Bot token found (length: {len(settings.bot_token)})")
    else:
        print("   ❌ Bot token not found!")
        print("   Please add BOT_TOKEN to .env file")
        return False
    
    # Check FFmpeg
    print("\n2. Checking FFmpeg...")
    import shutil
    if shutil.which('ffmpeg'):
        print("   ✅ FFmpeg is installed")
    else:
        print("   ⚠️  FFmpeg not found")
        print("   Video merging may not work")
    
    # Check directories
    print("\n3. Checking directories...")
    settings.temp_path.mkdir(parents=True, exist_ok=True)
    settings.logs_path.mkdir(parents=True, exist_ok=True)
    print(f"   ✅ Temp directory: {settings.temp_path}")
    print(f"   ✅ Logs directory: {settings.logs_path}")
    
    # Check database
    print("\n4. Checking database...")
    try:
        await db_manager.initialize()
        print("   ✅ Database initialized")
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        return False
    
    # Test yt-dlp
    print("\n5. Testing yt-dlp...")
    try:
        import yt_dlp
        print(f"   ✅ yt-dlp version: {yt_dlp.version.__version__}")
    except Exception as e:
        print(f"   ❌ yt-dlp error: {e}")
        return False
    
    print("\n" + "="*50)
    print("✅ All checks passed!")
    print("="*50)
    print("\nYou can now run the bot with:")
    print("  python3 main.py")
    print("or:")
    print("  bash run.sh")
    print()
    return True


if __name__ == "__main__":
    success = asyncio.run(test_setup())
    sys.exit(0 if success else 1)
