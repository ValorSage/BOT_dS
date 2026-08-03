from telegram import Update
from telegram.ext import ContextTypes
from config.constants import MSG_START
from database.db_manager import db_manager
from database.models import User
from utils.logger import get_logger
from datetime import datetime

logger = get_logger(__name__)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle /start command
    
    Args:
        update: Telegram update
        context: Bot context
    """
    try:
        user = update.effective_user
        chat_id = update.effective_chat.id
        
        logger.info(f"User {user.id} started the bot")
        
        # Add or update user in database
        db_user = User(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            created_at=datetime.now()
        )
        
        # Check if user exists
        existing_user = await db_manager.get_user(user.id)
        if existing_user:
            db_user.total_downloads = existing_user.total_downloads
            db_user.created_at = existing_user.created_at
        
        await db_manager.add_or_update_user(db_user)
        
        # Send welcome message
        await context.bot.send_message(
            chat_id=chat_id,
            text=MSG_START,
            parse_mode='HTML'
        )
        
    except Exception as e:
        logger.error(f"Error in start command: {e}")
        await update.message.reply_text(
            "❌ حدث خطأ. الرجاء المحاولة مرة أخرى."
        )
