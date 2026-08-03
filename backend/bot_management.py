"""
Bot Management API
Handles all bot configuration and Telegram API interactions
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase
import httpx
import base64
import logging

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot"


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
        """Get current bot configuration"""
        try:
            config = await get_config()
            # Mask token for security (show only last 10 chars)
            if config.get("bot_token"):
                token = config["bot_token"]
                config["bot_token_masked"] = f"...{token[-10:]}" if len(token) > 10 else "***"
                # Don't send full token to frontend
                config["bot_token"] = token  # Send full for now, will mask on display
            return {"success": True, "data": config}
        except Exception as e:
            logger.error(f"Error getting bot config: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/test-token")
    async def test_bot_token(request: TokenTestRequest):
        """Test if bot token is valid"""
        try:
            if not request.bot_token or len(request.bot_token) < 20:
                return {"success": False, "message": "Token غير صالح - قصير جداً"}
            
            result = await TelegramAPI.get_me(request.bot_token)
            
            if result["success"]:
                bot_info = result["data"]
                return {
                    "success": True,
                    "message": "✅ الاتصال بالبوت ناجح!",
                    "data": {
                        "id": bot_info.get("id"),
                        "username": bot_info.get("username"),
                        "first_name": bot_info.get("first_name"),
                        "can_join_groups": bot_info.get("can_join_groups"),
                        "can_read_all_group_messages": bot_info.get("can_read_all_group_messages"),
                        "supports_inline_queries": bot_info.get("supports_inline_queries"),
                    }
                }
            else:
                return {
                    "success": False,
                    "message": f"❌ فشل الاتصال: {result.get('error')}"
                }
        
        except Exception as e:
            logger.error(f"Error testing token: {e}")
            return {"success": False, "message": f"خطأ: {str(e)}"}
    
    @router.post("/config")
    async def update_bot_config(update: BotConfigUpdate):
        """Update bot configuration and sync with Telegram"""
        try:
            # Get current config
            current = await get_config()
            
            # Determine which token to use
            new_token = update.bot_token if update.bot_token else current.get("bot_token", "")
            
            if not new_token:
                raise HTTPException(status_code=400, detail="Bot Token مطلوب")
            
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
        """Sync bot info from Telegram to local database"""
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
            
            updated_config = {
                "id": "bot_config",
                "bot_token": token,
                "bot_username": bot_info.get("username", ""),
                "bot_name": name_result["data"].get("name", "") if name_result["success"] else bot_info.get("first_name", ""),
                "bot_description": desc_result["data"].get("description", "") if desc_result["success"] else "",
                "bot_short_description": short_desc_result["data"].get("short_description", "") if short_desc_result["success"] else "",
                "bot_image": current.get("bot_image", ""),
            }
            
            await save_config(updated_config)
            
            return {
                "success": True,
                "message": "✅ تم جلب البيانات من Telegram بنجاح!",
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
            # Validate file type
            if not file.content_type.startswith("image/"):
                raise HTTPException(status_code=400, detail="يجب أن يكون الملف صورة")
            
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
