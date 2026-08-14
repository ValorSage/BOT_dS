"""
Bot Management API
Handles all bot configuration and Telegram API interactions
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, timezone
from pathlib import Path
from motor.motor_asyncio import AsyncIOMotorDatabase
import httpx
import base64
import logging

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot"

import re

# Strict regex pattern for Telegram Bot Token validation to prevent SSRF and path traversal
BOT_TOKEN_PATTERN = re.compile(r"^\d+:[A-Za-z0-9_-]+$")

def validate_bot_token(token: str) -> bool:
    """Validate Telegram Bot Token format to prevent SSRF, path traversal, etc."""
    return bool(BOT_TOKEN_PATTERN.match(token))


# ===================== Models =====================

class BotConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = "bot_config"
    bot_token: Optional[str] = ""
    bot_name: Optional[str] = ""
    bot_username: Optional[str] = ""
    bot_description: Optional[str] = ""
    bot_short_description: Optional[str] = ""
    bot_image: Optional[str] = ""  # base64 encoded
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BotConfigUpdate(BaseModel):
    bot_token: Optional[str] = None
    bot_name: Optional[str] = None
    bot_description: Optional[str] = None
    bot_short_description: Optional[str] = None
    bot_image: Optional[str] = None


class TokenTestRequest(BaseModel):
    bot_token: str


class TelegramResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None


# ===================== Telegram API Client =====================

class TelegramAPI:
    """Client for Telegram Bot API"""
    
    @staticmethod
    async def call_method(token: str, method: str, params: Optional[dict] = None) -> dict:
        """Call Telegram Bot API method"""
        # Validate bot token format before outbound network requests
        if not validate_bot_token(token):
            return {"success": False, "error": "البوت توكن غير صالح - تنسيق خاطئ"}
        url = f"{TELEGRAM_API_BASE}{token}/{method}"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                if params:
                    response = await client.post(url, json=params)
                else:
                    response = await client.get(url)
                
                data = response.json()
                
                if not data.get("ok"):
                    error_desc = data.get("description", "Unknown error")
                    return {"success": False, "error": error_desc}
                
                return {"success": True, "data": data.get("result")}
            
            except httpx.TimeoutException:
                return {"success": False, "error": "انتهت مهلة الاتصال بـ Telegram"}
            except Exception as e:
                logger.error(f"Telegram API error: {e}")
                return {"success": False, "error": str(e)}
    
    @staticmethod
    async def get_me(token: str) -> dict:
        """Get bot info"""
        return await TelegramAPI.call_method(token, "getMe")
    
    @staticmethod
    async def set_my_name(token: str, name: str) -> dict:
        """Set bot name"""
        return await TelegramAPI.call_method(token, "setMyName", {"name": name})
    
    @staticmethod
    async def set_my_description(token: str, description: str) -> dict:
        """Set bot description (long)"""
        return await TelegramAPI.call_method(token, "setMyDescription", {"description": description})
    
    @staticmethod
    async def set_my_short_description(token: str, short_description: str) -> dict:
        """Set bot short description"""
        return await TelegramAPI.call_method(token, "setMyShortDescription", {"short_description": short_description})
    
    @staticmethod
    async def get_my_name(token: str) -> dict:
        """Get bot name"""
        return await TelegramAPI.call_method(token, "getMyName")
    
    @staticmethod
    async def get_my_description(token: str) -> dict:
        """Get bot description"""
        return await TelegramAPI.call_method(token, "getMyDescription")
    
    @staticmethod
    async def get_my_short_description(token: str) -> dict:
        """Get bot short description"""
        return await TelegramAPI.call_method(token, "getMyShortDescription")

    @staticmethod
    async def get_user_profile_photos(token: str, user_id: int) -> dict:
        """Get user (bot) profile photos"""
        return await TelegramAPI.call_method(
            token, "getUserProfilePhotos", {"user_id": user_id, "limit": 1}
        )

    @staticmethod
    async def get_file(token: str, file_id: str) -> dict:
        """Get file info to build download URL"""
        return await TelegramAPI.call_method(token, "getFile", {"file_id": file_id})

    @staticmethod
    async def download_file_bytes(token: str, file_path: str) -> Optional[bytes]:
        """Download file from Telegram servers"""
        # Validate bot token format before outbound network requests
        if not validate_bot_token(token):
            return None
        url = f"https://api.telegram.org/file/bot{token}/{file_path}"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.content
                return None
        except Exception as e:
            logger.error(f"Failed to download file: {e}")
            return None

    @staticmethod
    async def get_bot_avatar(token: str, bot_id: int) -> Optional[str]:
        """
        Get bot avatar as base64 data URL
        Uses getUserProfilePhotos + getFile + download
        """
        try:
            # Step 1: Get profile photos
            photos_result = await TelegramAPI.get_user_profile_photos(token, bot_id)
            if not photos_result["success"]:
                return None

            photos_data = photos_result["data"]
            if photos_data.get("total_count", 0) == 0:
                return None

            # Get largest photo from first photo set
            photos = photos_data.get("photos", [])
            if not photos or not photos[0]:
                return None

            # Get the largest size (last in the array)
            largest_photo = photos[0][-1]
            file_id = largest_photo.get("file_id")
            if not file_id:
                return None

            # Step 2: Get file info
            file_result = await TelegramAPI.get_file(token, file_id)
            if not file_result["success"]:
                return None

            file_path = file_result["data"].get("file_path")
            if not file_path:
                return None

            # Step 3: Download the file
            file_bytes = await TelegramAPI.download_file_bytes(token, file_path)
            if not file_bytes:
                return None

            # Determine mime type from extension
            ext = file_path.split(".")[-1].lower() if "." in file_path else "jpg"
            if ext not in ("jpg", "jpeg", "png", "gif", "webp"):
                ext = "jpg"
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"

            # Convert to base64 data URL
            b64 = base64.b64encode(file_bytes).decode("utf-8")
            return f"data:{mime};base64,{b64}"

        except Exception as e:
            logger.error(f"Failed to get bot avatar: {e}")
            return None


# ===================== Router Factory =====================

def create_bot_router(db: AsyncIOMotorDatabase) -> APIRouter:
    """Create bot management router with database dependency"""
    
    router = APIRouter(prefix="/bot", tags=["Bot Management"])
    collection = db.bot_config
    
    async def get_config() -> dict:
        """Get bot config from database"""
        doc = await collection.find_one({"id": "bot_config"}, {"_id": 0})
        if not doc:
            # Create default config
            default_config = BotConfig().model_dump()
            default_config['updated_at'] = default_config['updated_at'].isoformat()
            await collection.insert_one(default_config)
            # Fetch again without _id
            doc = await collection.find_one({"id": "bot_config"}, {"_id": 0})
        # Ensure _id is not present
        if doc and "_id" in doc:
            del doc["_id"]
        return doc or {}
    
    async def save_config(config: dict) -> None:
        """Save bot config to database"""
        config['updated_at'] = datetime.now(timezone.utc).isoformat()
        await collection.update_one(
            {"id": "bot_config"},
            {"$set": config},
            upsert=True
        )
    
    # ==================== Endpoints ====================
    
    @router.get("/config")
    async def get_bot_config():
        """Get current bot configuration (token is masked for security)"""
        try:
            config = await get_config()
            token = config.get("bot_token", "") or ""
            # Return a masked token; frontend uses `has_token` to know if configured
            config["has_token"] = bool(token)
            config["bot_token_masked"] = (
                f"{token[:6]}...{token[-6:]}" if len(token) >= 20 else ""
            )
            # Never return the full token in responses
            config["bot_token"] = ""
            return {"success": True, "data": config}
        except Exception as e:
            logger.error(f"Error getting bot config: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/test-token")
    async def test_bot_token(request: TokenTestRequest):
        """Test token AND fetch complete bot info from Telegram (auto-fetch all data)"""
        try:
            # Validate format with strict regex to prevent SSRF and path traversal
            if not request.bot_token or not validate_bot_token(request.bot_token) or len(request.bot_token) < 20:
                return {"success": False, "message": "Token غير صالح"}

            token = request.bot_token

            # Step 1: getMe
            me_result = await TelegramAPI.get_me(token)
            if not me_result["success"]:
                return {
                    "success": False,
                    "message": f"❌ فشل الاتصال: {me_result.get('error')}"
                }

            bot_info = me_result["data"]
            bot_id = bot_info.get("id")

            # Step 2: Fetch all other details in parallel (best-effort)
            name_result = await TelegramAPI.get_my_name(token)
            desc_result = await TelegramAPI.get_my_description(token)
            short_desc_result = await TelegramAPI.get_my_short_description(token)

            # Step 3: Try to fetch avatar
            avatar_data_url = await TelegramAPI.get_bot_avatar(token, bot_id) if bot_id else None

            return {
                "success": True,
                "message": "✅ تم الاتصال بالبوت وجلب جميع البيانات بنجاح!",
                "data": {
                    "id": bot_info.get("id"),
                    "username": bot_info.get("username"),
                    "first_name": bot_info.get("first_name"),
                    "name": name_result["data"].get("name", bot_info.get("first_name", "")) if name_result["success"] else bot_info.get("first_name", ""),
                    "description": desc_result["data"].get("description", "") if desc_result["success"] else "",
                    "short_description": short_desc_result["data"].get("short_description", "") if short_desc_result["success"] else "",
                    "can_join_groups": bot_info.get("can_join_groups"),
                    "can_read_all_group_messages": bot_info.get("can_read_all_group_messages"),
                    "supports_inline_queries": bot_info.get("supports_inline_queries"),
                    "avatar": avatar_data_url,
                    "has_avatar": avatar_data_url is not None,
                }
            }

        except Exception as e:
            logger.error(f"Error testing token: {e}")
            return {"success": False, "message": f"خطأ: {str(e)}"}
    
    @router.post("/config")
    async def update_bot_config(update: BotConfigUpdate):
        """Update bot configuration and sync with Telegram"""
        try:
            # Validate bot_image prefix to prevent malicious data URLs (XSS, etc.)
            if update.bot_image:
                ALLOWED_PREFIXES = (
                    "data:image/png;base64,",
                    "data:image/jpeg;base64,",
                    "data:image/jpg;base64,",
                    "data:image/gif;base64,",
                    "data:image/webp;base64,"
                )
                if not update.bot_image.startswith(ALLOWED_PREFIXES):
                    raise HTTPException(
                        status_code=400,
                        detail="صيغة الصورة غير صالحة. يجب أن تكون الصورة بصيغة base64 وبنوع PNG, JPEG, GIF أو WEBP"
                    )

            # Get current config
            current = await get_config()
            
            # Determine which token to use
            new_token = update.bot_token if update.bot_token else current.get("bot_token", "")
            
            if not new_token:
                raise HTTPException(status_code=400, detail="Bot Token مطلوب")
            
            # Validate format with strict regex to prevent SSRF and path traversal
            if not validate_bot_token(new_token):
                raise HTTPException(status_code=400, detail="البوت توكن غير صالح")

            # Verify token by calling getMe
            token_check = await TelegramAPI.get_me(new_token)
            if not token_check["success"]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Token غير صالح: {token_check.get('error')}"
                )
            
            bot_info = token_check["data"]
            
            # Sync changes with Telegram
            sync_results = []
            
            # Update name on Telegram
            if update.bot_name is not None and update.bot_name != current.get("bot_name"):
                result = await TelegramAPI.set_my_name(new_token, update.bot_name)
                sync_results.append({
                    "field": "name",
                    "success": result["success"],
                    "error": result.get("error")
                })
            
            # Update description on Telegram
            if update.bot_description is not None and update.bot_description != current.get("bot_description"):
                result = await TelegramAPI.set_my_description(new_token, update.bot_description)
                sync_results.append({
                    "field": "description",
                    "success": result["success"],
                    "error": result.get("error")
                })
            
            # Update short description on Telegram
            if update.bot_short_description is not None and update.bot_short_description != current.get("bot_short_description"):
                result = await TelegramAPI.set_my_short_description(new_token, update.bot_short_description)
                sync_results.append({
                    "field": "short_description",
                    "success": result["success"],
                    "error": result.get("error")
                })
            
            # Build updated config
            updated_config = {
                "id": "bot_config",
                "bot_token": new_token,
                "bot_username": bot_info.get("username", ""),
                "bot_name": update.bot_name if update.bot_name is not None else current.get("bot_name", bot_info.get("first_name", "")),
                "bot_description": update.bot_description if update.bot_description is not None else current.get("bot_description", ""),
                "bot_short_description": update.bot_short_description if update.bot_short_description is not None else current.get("bot_short_description", ""),
                "bot_image": update.bot_image if update.bot_image is not None else current.get("bot_image", ""),
            }
            
            # Save to database
            await save_config(updated_config)
            
            # Check if any sync failed
            failed_syncs = [r for r in sync_results if not r["success"]]
            
            return {
                "success": True,
                "message": "✅ تم حفظ الإعدادات بنجاح!" if not failed_syncs else "⚠️ تم الحفظ مع بعض التحذيرات",
                "sync_results": sync_results,
                "data": updated_config
            }
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating bot config: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/sync-from-telegram")
    async def sync_from_telegram():
        """Sync bot info from Telegram to local database (including avatar)"""
        try:
            current = await get_config()
            token = current.get("bot_token")
            
            if not token:
                raise HTTPException(status_code=400, detail="لا يوجد Token محفوظ")
            
            # Get all info from Telegram
            me_result = await TelegramAPI.get_me(token)
            if not me_result["success"]:
                raise HTTPException(status_code=400, detail=me_result.get("error"))
            
            name_result = await TelegramAPI.get_my_name(token)
            desc_result = await TelegramAPI.get_my_description(token)
            short_desc_result = await TelegramAPI.get_my_short_description(token)
            
            bot_info = me_result["data"]
            bot_id = bot_info.get("id")

            # Fetch avatar from Telegram
            avatar_data_url = await TelegramAPI.get_bot_avatar(token, bot_id) if bot_id else None

            updated_config = {
                "id": "bot_config",
                "bot_token": token,
                "bot_username": bot_info.get("username", ""),
                "bot_name": name_result["data"].get("name", "") if name_result["success"] else bot_info.get("first_name", ""),
                "bot_description": desc_result["data"].get("description", "") if desc_result["success"] else "",
                "bot_short_description": short_desc_result["data"].get("short_description", "") if short_desc_result["success"] else "",
                "bot_image": avatar_data_url or current.get("bot_image", ""),
            }
            
            await save_config(updated_config)
            
            return {
                "success": True,
                "message": "✅ تم جلب جميع البيانات من Telegram (بما فيها الصورة)!" if avatar_data_url else "✅ تم جلب البيانات (لا توجد صورة للبوت في Telegram)",
                "data": updated_config
            }
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error syncing from Telegram: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/upload-image")
    async def upload_bot_image(file: UploadFile = File(...)):
        """Upload bot profile image (stored locally as base64)"""
        try:
            # Validate file type using a strict safe whitelist
            ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/gif", "image/webp"}
            if file.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="نوع ملف الصورة غير مسموح به. الأنواع المسموحة هي: PNG, JPEG, GIF, WEBP"
                )

            # Validate file extension as well (prevent bypass via MIME manipulation)
            ext = Path(file.filename or "").suffix.lower()
            ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
            if ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail="امتداد الملف غير مسموح به."
                )
            
            # Read file
            contents = await file.read()
            
            # Check size (max 5MB)
            if len(contents) > 5 * 1024 * 1024:
                raise HTTPException(status_code=400, detail="حجم الصورة كبير جداً (الحد الأقصى 5MB)")
            
            # Convert to base64
            image_base64 = base64.b64encode(contents).decode('utf-8')
            image_data_url = f"data:{file.content_type};base64,{image_base64}"
            
            # Save to database
            current = await get_config()
            current["bot_image"] = image_data_url
            await save_config(current)
            
            return {
                "success": True,
                "message": "✅ تم رفع الصورة بنجاح!",
                "data": {"image": image_data_url}
            }
        
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error uploading image: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.get("/status")
    async def get_bot_status():
        """Get bot connection status"""
        try:
            current = await get_config()
            token = current.get("bot_token")
            
            if not token:
                return {
                    "success": True,
                    "data": {
                        "connected": False,
                        "message": "لم يتم إعداد Token بعد"
                    }
                }
            
            result = await TelegramAPI.get_me(token)
            
            if result["success"]:
                return {
                    "success": True,
                    "data": {
                        "connected": True,
                        "bot_info": result["data"],
                        "message": "متصل"
                    }
                }
            else:
                return {
                    "success": True,
                    "data": {
                        "connected": False,
                        "message": result.get("error", "غير متصل")
                    }
                }
        except Exception as e:
            logger.error(f"Error getting bot status: {e}")
            return {
                "success": False,
                "data": {"connected": False, "message": str(e)}
            }
    
    return router
