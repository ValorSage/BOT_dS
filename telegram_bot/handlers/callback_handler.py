from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ChatAction
from pathlib import Path
import asyncio
from utils.logger import get_logger
from utils.file_manager import file_manager
from cache.cache_manager import cache_manager
from services.format_selector.quality_selector import quality_selector
from services.downloader.video_downloader import video_downloader
from services.downloader.audio_downloader import audio_downloader
from services.media_processor.video_processor import video_processor
from services.media_processor.audio_processor import audio_processor
from database.db_manager import db_manager
from database.models import Download
from datetime import datetime
from config.constants import (
    CB_VIDEO, CB_AUDIO, CB_QUALITY, CB_CANCEL,
    MSG_CHOOSE_QUALITY, MSG_DOWNLOADING, MSG_PROCESSING,
    MSG_UPLOADING, MSG_ERROR, MSG_SUCCESS, MSG_TIMEOUT,
    MSG_TOO_LARGE
)
from config.settings import settings

logger = get_logger(__name__)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle inline keyboard callbacks
    
    Args:
        update: Telegram update
        context: Bot context
    """
    query = update.callback_query
    await query.answer()
    
    try:
        data = query.data
        user_id = update.effective_user.id
        chat_id = update.effective_chat.id
        
        logger.info(f"Callback from user {user_id}: {data}")
        
        # Parse callback data
        parts = data.split(':', 1)
        action = parts[0]
        
        if action == CB_VIDEO:
            # Show video quality options
            session_id = parts[1]
            await show_video_qualities(query, session_id, chat_id, context)
        
        elif action == CB_AUDIO:
            # Start audio download
            session_id = parts[1]
            await download_audio(query, session_id, user_id, chat_id, context)
        
        elif action == CB_QUALITY:
            # Start video download with selected quality
            _, session_id, height = data.split(':', 2)
            await download_video(query, session_id, height, user_id, chat_id, context)
        
        elif action == CB_CANCEL:
            await query.edit_message_text("❌ تم الإلغاء.")
    
    except Exception as e:
        logger.error(f"Error in callback handler: {e}")
        await query.edit_message_text(MSG_ERROR)


async def show_video_qualities(query, session_id: str, chat_id: int, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Show available video quality options
    
    Args:
        query: Callback query
        session_id: Session ID
        chat_id: Chat ID
        context: Bot context
    """
    try:
        # Get session data
        session = cache_manager.get_session(session_id)
        if not session:
            await query.edit_message_text("❌ انتهت صلاحية الجلسة. أرسل الرابط مرة أخرى.")
            return
        
        metadata = session['metadata']
        video_formats = metadata.get('video_formats', [])
        
        if not video_formats:
            await query.edit_message_text("❌ لا توجد جودات فيديو متوفرة.")
            return
        
        # Get available qualities
        qualities = quality_selector.get_available_qualities(video_formats)
        
        if not qualities:
            await query.edit_message_text("❌ لا توجد جودات متوفرة.")
            return
        
        # Create keyboard with quality options
        keyboard = []
        for height_str, label, has_audio in qualities:
            callback_data = f"{CB_QUALITY}:{session_id}:{height_str}"
            keyboard.append([
                InlineKeyboardButton(f"📺 {label}", callback_data=callback_data)
            ])
        
        # Add cancel button
        keyboard.append([
            InlineKeyboardButton("❌ إلغاء", callback_data=f"{CB_CANCEL}:{session_id}")
        ])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.edit_message_caption(
            caption=f"{query.message.caption}\n\n{MSG_CHOOSE_QUALITY}",
            reply_markup=reply_markup
        )
    
    except Exception as e:
        logger.error(f"Error showing video qualities: {e}")
        await query.edit_message_text(MSG_ERROR)


async def download_video(
    query, 
    session_id: str, 
    height: str, 
    user_id: int, 
    chat_id: int, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Download video with selected quality
    
    Args:
        query: Callback query
        session_id: Session ID
        height: Selected video height
        user_id: User ID
        chat_id: Chat ID
        context: Bot context
    """
    download_dir = None
    
    try:
        # Get session data (FRESH - not from cache storage, but re-extract if needed)
        session = cache_manager.get_session(session_id)
        if not session:
            await query.edit_message_text("❌ انتهت صلاحية الجلسة. أرسل الرابط مرة أخرى.")
            return
        
        url = session['url']
        metadata = session['metadata']
        video_formats = metadata.get('video_formats', [])
        audio_formats = metadata.get('audio_formats', [])
        title = metadata['title']
        
        # Create download record
        download_record = Download(
            user_id=user_id,
            url=url,
            platform=metadata['platform'],
            title=title,
            download_type='video',
            quality=f"{height}p",
            duration_seconds=metadata['duration'],
            status='downloading'
        )
        download_id = await db_manager.create_download(download_record)
        
        # Select format
        video_format = quality_selector.select_format(video_formats, height)
        if not video_format:
            await query.edit_message_text("❌ الجودة المحددة غير متوفرة.")
            return
        
        # Update message
        await query.edit_message_caption(caption=MSG_DOWNLOADING)
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VIDEO)
        
        # Create download directory
        download_dir = file_manager.create_download_dir(user_id, session_id)
        
        # Check if video has audio
        needs_merge = quality_selector.needs_merge(video_format)
        
        final_video_path = None
        
        if needs_merge:
            # Download video and audio separately, then merge
            logger.info(f"Video needs merge. Downloading separately...")
            
            # Select best audio
            audio_format = quality_selector.select_best_audio(audio_formats)
            if not audio_format:
                await query.edit_message_text("❌ لم يتم العثور على صوت مناسب.")
                return
            
            # Download both
            result = await video_downloader.download_with_audio(
                url,
                video_format['format_id'],
                audio_format['format_id'],
                download_dir,
                title
            )
            
            if not result:
                await db_manager.update_download_status(download_id, 'failed', 'Download failed')
                await query.edit_message_text(MSG_ERROR)
                return
            
            video_path, audio_path = result
            
            # Merge video and audio
            await query.edit_message_caption(caption=MSG_PROCESSING)
            await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VIDEO)
            
            final_video_path = download_dir / f"{title}_final.mp4"
            
            success = await video_processor.merge_video_audio(
                video_path,
                audio_path,
                final_video_path
            )
            
            if not success:
                await db_manager.update_download_status(download_id, 'failed', 'Merge failed')
                await query.edit_message_text(MSG_ERROR)
                return
            
            # Clean up intermediate files
            video_path.unlink(missing_ok=True)
            audio_path.unlink(missing_ok=True)
        
        else:
            # Download video with audio
            logger.info(f"Video has audio. Downloading directly...")
            
            final_video_path = await video_downloader.download_video(
                url,
                video_format['format_id'],
                download_dir,
                title
            )
            
            if not final_video_path:
                await db_manager.update_download_status(download_id, 'failed', 'Download failed')
                await query.edit_message_text(MSG_ERROR)
                return
        
        # Check file size
        file_size_mb = file_manager.get_file_size_mb(final_video_path)
        
        if file_size_mb > settings.max_file_size_mb:
            await query.edit_message_text(MSG_TOO_LARGE)
            await db_manager.update_download_status(download_id, 'failed', 'File too large')
            return
        
        # Upload to Telegram
        await query.edit_message_caption(caption=MSG_UPLOADING)
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VIDEO)
        
        with open(final_video_path, 'rb') as video_file:
            await context.bot.send_video(
                chat_id=chat_id,
                video=video_file,
                caption=f"✅ {title}\n\n📺 الجودة: {height}p",
                supports_streaming=True,
                width=video_format.get('width'),
                height=video_format.get('height'),
                duration=metadata['duration']
            )
        
        # Update success message
        await query.edit_message_caption(caption=MSG_SUCCESS)
        
        # Update database
        await db_manager.update_download_status(download_id, 'completed', completed=True)
        await db_manager.increment_user_downloads(user_id)
        
        logger.info(f"Video download completed for user {user_id}")
        
    except Exception as e:
        logger.error(f"Error downloading video: {e}")
        await query.edit_message_text(MSG_ERROR)
    
    finally:
        # Clean up files
        if download_dir:
            await file_manager.cleanup_user_files(user_id, session_id)
        
        # Clear session
        cache_manager.clear_session(session_id)


async def download_audio(
    query, 
    session_id: str, 
    user_id: int, 
    chat_id: int, 
    context: ContextTypes.DEFAULT_TYPE
) -> None:
    """
    Download audio from video
    
    Args:
        query: Callback query
        session_id: Session ID
        user_id: User ID
        chat_id: Chat ID
        context: Bot context
    """
    download_dir = None
    
    try:
        # Get session data
        session = cache_manager.get_session(session_id)
        if not session:
            await query.edit_message_text("❌ انتهت صلاحية الجلسة. أرسل الرابط مرة أخرى.")
            return
        
        url = session['url']
        metadata = session['metadata']
        title = metadata['title']
        
        # Create download record
        download_record = Download(
            user_id=user_id,
            url=url,
            platform=metadata['platform'],
            title=title,
            download_type='audio',
            duration_seconds=metadata['duration'],
            status='downloading'
        )
        download_id = await db_manager.create_download(download_record)
        
        # Update message
        await query.edit_message_caption(caption=MSG_DOWNLOADING)
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_AUDIO)
        
        # Create download directory
        download_dir = file_manager.create_download_dir(user_id, session_id)
        
        # Download audio
        audio_path = await audio_downloader.download_audio(
            url,
            download_dir,
            title
        )
        
        if not audio_path:
            await db_manager.update_download_status(download_id, 'failed', 'Download failed')
            await query.edit_message_text(MSG_ERROR)
            return
        
        # Check file size
        file_size_mb = file_manager.get_file_size_mb(audio_path)
        
        if file_size_mb > settings.max_file_size_mb:
            await query.edit_message_text(MSG_TOO_LARGE)
            await db_manager.update_download_status(download_id, 'failed', 'File too large')
            return
        
        # Upload to Telegram
        await query.edit_message_caption(caption=MSG_UPLOADING)
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_AUDIO)
        
        with open(audio_path, 'rb') as audio_file:
            await context.bot.send_audio(
                chat_id=chat_id,
                audio=audio_file,
                caption=f"✅ {title}",
                title=title,
                duration=metadata['duration']
            )
        
        # Update success message
        await query.edit_message_caption(caption=MSG_SUCCESS)
        
        # Update database
        await db_manager.update_download_status(download_id, 'completed', completed=True)
        await db_manager.increment_user_downloads(user_id)
        
        logger.info(f"Audio download completed for user {user_id}")
        
    except Exception as e:
        logger.error(f"Error downloading audio: {e}")
        await query.edit_message_text(MSG_ERROR)
    
    finally:
        # Clean up files
        if download_dir:
            await file_manager.cleanup_user_files(user_id, session_id)
        
        # Clear session
        cache_manager.clear_session(session_id)
