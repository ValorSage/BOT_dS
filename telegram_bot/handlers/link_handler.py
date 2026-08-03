from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ChatAction
from utils.validators import validate_url, is_supported_platform, extract_platform_name
from utils.logger import get_logger
from services.extractor.metadata_extractor import metadata_extractor
from cache.cache_manager import cache_manager
from config.constants import (
    MSG_INVALID_LINK, MSG_UNSUPPORTED_PLATFORM, 
    MSG_EXTRACTING, MSG_ERROR, MSG_PRIVATE_VIDEO,
    MSG_CHOOSE_FORMAT, CB_VIDEO, CB_AUDIO
)

logger = get_logger(__name__)


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle video link messages
    
    Args:
        update: Telegram update
        context: Bot context
    """
    try:
        message = update.message
        url = message.text.strip()
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        
        logger.info(f"User {user_id} sent link: {url}")
        
        # Validate URL
        if not validate_url(url):
            await message.reply_text(MSG_INVALID_LINK)
            return
        
        # Check if platform is supported
        if not is_supported_platform(url):
            await message.reply_text(MSG_UNSUPPORTED_PLATFORM)
            return
        
        # Send extracting message
        status_msg = await message.reply_text(MSG_EXTRACTING)
        
        # Show typing action
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        
        # Check cache first
        metadata = cache_manager.get_metadata(url)
        
        if not metadata:
            # Extract metadata
            metadata = await metadata_extractor.extract_metadata(url)
            
            if not metadata:
                await status_msg.edit_text(MSG_PRIVATE_VIDEO)
                return
            
            # Cache metadata
            cache_manager.cache_metadata(url, metadata)
        
        # Create session
        session_id = cache_manager.create_session(user_id, url, metadata)
        
        # Format metadata message
        title = metadata['title']
        duration = metadata['duration_str']
        platform = extract_platform_name(url) or metadata['platform']
        thumbnail = metadata.get('thumbnail')
        
        info_text = f"""
📹 <b>{title}</b>

⏱ <b>المدة:</b> {duration}
🌐 <b>المنصة:</b> {platform}

{MSG_CHOOSE_FORMAT}
"""
        
        # Create inline keyboard
        keyboard = [
            [
                InlineKeyboardButton("🎬 تحميل فيديو", callback_data=f"{CB_VIDEO}:{session_id}"),
                InlineKeyboardButton("🎵 تحميل صوت", callback_data=f"{CB_AUDIO}:{session_id}")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Delete status message
        await status_msg.delete()
        
        # Send info with thumbnail
        if thumbnail:
            try:
                await context.bot.send_photo(
                    chat_id=chat_id,
                    photo=thumbnail,
                    caption=info_text,
                    reply_markup=reply_markup,
                    parse_mode='HTML'
                )
            except Exception as e:
                logger.warning(f"Failed to send thumbnail: {e}")
                await message.reply_text(
                    info_text,
                    reply_markup=reply_markup,
                    parse_mode='HTML'
                )
        else:
            await message.reply_text(
                info_text,
                reply_markup=reply_markup,
                parse_mode='HTML'
            )
        
    except Exception as e:
        logger.error(f"Error handling link: {e}")
        await message.reply_text(MSG_ERROR)
