from telegram.ext import Application
from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)


def create_bot_application() -> Application:
    """
    Create and configure the bot application
    
    Returns:
        Configured Application instance
    """
    if not settings.bot_token:
        raise ValueError("BOT_TOKEN not configured. Please set it in .env file")
    
    # Create application
    application = Application.builder().token(settings.bot_token).build()
    
    logger.info("Bot application created successfully")
    return application
