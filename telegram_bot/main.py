#!/usr/bin/env python3
"""
Telegram Video Downloader Bot
Main entry point
"""

import asyncio
import os
import signal
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from telegram.ext import CommandHandler, MessageHandler, CallbackQueryHandler, filters
from bot.bot_instance import create_bot_application
from handlers.start_handler import start_command
from handlers.link_handler import handle_link
from handlers.callback_handler import handle_callback
from database.db_manager import db_manager
from utils.logger import setup_logger, get_logger
from utils.file_manager import file_manager
from config.settings import settings

# Load environment variables
load_dotenv()

# Setup logging
setup_logger()
logger = get_logger(__name__)


async def periodic_cleanup():
    """
    Periodic cleanup task for old temporary files
    """
    while True:
        try:
            await asyncio.sleep(settings.cleanup_interval_minutes * 60)
            logger.info("Running periodic cleanup...")
            await file_manager.cleanup_old_files(settings.cleanup_interval_minutes)
        except Exception as e:
            logger.error(f"Error in periodic cleanup: {e}")


async def load_token_from_mongo() -> str:
    """Try to load bot token from MongoDB (Dashboard's storage)"""
    try:
        mongo_url = os.environ.get("MONGO_URL", "")
        db_name = os.environ.get("DB_NAME", "")
        if not mongo_url or not db_name:
            return ""
        
        from motor.motor_asyncio import AsyncIOMotorClient
        client = AsyncIOMotorClient(mongo_url)
        db = client[db_name]
        doc = await db.bot_config.find_one({"id": "bot_config"}, {"_id": 0})
        client.close()
        return (doc or {}).get("bot_token", "") or ""
    except Exception as e:
        logger.warning(f"Could not load token from MongoDB: {e}")
        return ""


async def start_bot():
    """
    Start the bot
    """
    try:
        logger.info("=" * 50)
        logger.info("Starting Telegram Video Downloader Bot")
        logger.info("=" * 50)
        
        # Load token: prefer .env; fallback to Dashboard's MongoDB
        if not settings.bot_token:
            logger.info("BOT_TOKEN not set in .env, trying MongoDB (Dashboard)...")
            mongo_token = await load_token_from_mongo()
            if mongo_token:
                settings.bot_token = mongo_token
                logger.info("✅ Loaded bot token from Dashboard (MongoDB)")
            else:
                logger.error("❌ No bot token found in .env or MongoDB")
                logger.error("Please set BOT_TOKEN in .env or configure via Dashboard")
                return
        
        # Initialize database
        logger.info("Initializing database...")
        await db_manager.initialize()
        
        # Create bot application
        logger.info("Creating bot application...")
        application = create_bot_application()
        
        # Register handlers
        logger.info("Registering handlers...")
        
        # Command handlers
        application.add_handler(CommandHandler("start", start_command))
        
        # Message handlers
        application.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                handle_link
            )
        )
        
        # Callback query handler
        application.add_handler(CallbackQueryHandler(handle_callback))
        
        # Start periodic cleanup task
        asyncio.create_task(periodic_cleanup())
        
        # Start bot
        logger.info("Starting bot polling...")
        logger.info("Bot is running! Press Ctrl+C to stop.")
        logger.info("=" * 50)
        
        await application.initialize()
        await application.start()
        await application.updater.start_polling(
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True
        )
        
        # Keep running
        await asyncio.Event().wait()
        
    except KeyboardInterrupt:
        logger.info("\nReceived stop signal. Shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise
    finally:
        # Cleanup
        logger.info("Cleaning up...")
        if 'application' in locals():
            await application.stop()
            await application.shutdown()
        await db_manager.close()
        logger.info("Bot stopped.")


def main():
    """
    Main entry point
    """
    try:
        # Check if FFmpeg is available
        import shutil
        if not shutil.which('ffmpeg'):
            logger.warning("FFmpeg not found! Video merging will not work.")
            logger.warning("Please install FFmpeg: apt-get install ffmpeg")
        
        # Run bot
        asyncio.run(start_bot())
        
    except KeyboardInterrupt:
        logger.info("\nExiting...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
