"""
System Monitoring API
Provides system status, services status, and download tracking
"""

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import shutil
import asyncio
import logging
import os

logger = logging.getLogger(__name__)


async def _run_cmd(cmd: list, timeout: float = 5.0) -> str:
    """Run subprocess command safely and return stdout"""
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return stdout.decode("utf-8", errors="ignore").strip()
    except asyncio.TimeoutError:
        return ""
    except Exception as e:
        logger.error(f"Command failed: {e}")
        return ""


async def get_supervisor_status() -> list:
    """Get status of all supervisor-managed services"""
    output = await _run_cmd(["sudo", "supervisorctl", "status"])
    if not output:
        return []

    services = []
    for line in output.split("\n"):
        parts = line.split()
        if len(parts) < 2:
            continue
        name = parts[0]
        status = parts[1]
        uptime = " ".join(parts[3:]) if len(parts) > 3 else ""

        services.append({
            "name": name,
            "status": status,
            "running": status == "RUNNING",
            "uptime": uptime,
        })
    return services


async def get_disk_usage() -> dict:
    """Get disk usage stats"""
    try:
        total, used, free = shutil.disk_usage("/app")
        return {
            "total_gb": round(total / (1024 ** 3), 2),
            "used_gb": round(used / (1024 ** 3), 2),
            "free_gb": round(free / (1024 ** 3), 2),
            "percent_used": round((used / total) * 100, 1),
        }
    except Exception as e:
        logger.error(f"Failed to get disk usage: {e}")
        return {}


async def get_memory_usage() -> dict:
    """Get memory usage from /proc/meminfo"""
    try:
        meminfo = {}
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip().split()[0]
                    meminfo[key] = int(value)

        total_kb = meminfo.get("MemTotal", 0)
        available_kb = meminfo.get("MemAvailable", 0)
        used_kb = total_kb - available_kb

        return {
            "total_mb": round(total_kb / 1024, 1),
            "used_mb": round(used_kb / 1024, 1),
            "available_mb": round(available_kb / 1024, 1),
            "percent_used": round((used_kb / total_kb) * 100, 1) if total_kb else 0,
        }
    except Exception as e:
        logger.error(f"Failed to get memory: {e}")
        return {}


def get_temp_files_info() -> dict:
    """Get info about temporary download files"""
    temp_dir = Path("/app/telegram_bot/temp")
    if not temp_dir.exists():
        return {"active_downloads": 0, "total_size_mb": 0, "sessions": []}

    total_size = 0
    sessions = []

    try:
        for user_dir in temp_dir.iterdir():
            if not user_dir.is_dir():
                continue
            for session_dir in user_dir.iterdir():
                if not session_dir.is_dir():
                    continue
                session_size = 0
                files = []
                for f in session_dir.iterdir():
                    if f.is_file():
                        size = f.stat().st_size
                        session_size += size
                        files.append({
                            "name": f.name,
                            "size_mb": round(size / (1024 * 1024), 2),
                        })
                total_size += session_size
                if files:
                    sessions.append({
                        "user_id": user_dir.name,
                        "session_id": session_dir.name,
                        "size_mb": round(session_size / (1024 * 1024), 2),
                        "files": files,
                    })
    except Exception as e:
        logger.error(f"Failed to scan temp files: {e}")

    return {
        "active_downloads": len(sessions),
        "total_size_mb": round(total_size / (1024 * 1024), 2),
        "sessions": sessions,
    }


def create_monitoring_router(db: AsyncIOMotorDatabase) -> APIRouter:
    """Create monitoring router"""
    router = APIRouter(prefix="/monitoring", tags=["Monitoring"])

    @router.get("/system")
    async def get_system_info():
        """Get complete system status"""
        try:
            services = await get_supervisor_status()
            disk = await get_disk_usage()
            memory = await get_memory_usage()
            temp_info = get_temp_files_info()

            return {
                "success": True,
                "data": {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "services": services,
                    "disk": disk,
                    "memory": memory,
                    "temp_files": temp_info,
                }
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    @router.get("/services")
    async def get_services():
        """Get supervisor services status"""
        try:
            services = await get_supervisor_status()
            return {"success": True, "data": services}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.post("/services/{service_name}/{action}")
    async def control_service(service_name: str, action: str):
        """Control a service (start/stop/restart)"""
        # Whitelist services that can be controlled
        ALLOWED_SERVICES = {"backend", "frontend", "mongodb"}
        ALLOWED_ACTIONS = {"start", "stop", "restart"}

        if service_name not in ALLOWED_SERVICES:
            raise HTTPException(status_code=400, detail=f"الخدمة {service_name} غير مسموحة")
        if action not in ALLOWED_ACTIONS:
            raise HTTPException(status_code=400, detail=f"الإجراء {action} غير صالح")

        # Prevent user from stopping the backend itself (would kill this request)
        if service_name == "backend" and action == "stop":
            raise HTTPException(
                status_code=400,
                detail="لا يمكن إيقاف السيرفر من واجهته - استخدم restart"
            )

        try:
            output = await _run_cmd(["sudo", "supervisorctl", action, service_name], timeout=15.0)
            services = await get_supervisor_status()
            return {
                "success": True,
                "message": f"✅ تم تنفيذ {action} على {service_name}",
                "output": output,
                "services": services,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.get("/downloads")
    async def get_downloads_info():
        """Get info about active downloads and temp files"""
        try:
            info = get_temp_files_info()
            return {"success": True, "data": info}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.get("/downloads/history")
    async def get_downloads_history(limit: int = 20):
        """Get download history from bot's SQLite database"""
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=400,
                detail="يجب أن تكون قيمة الحد بين 1 و 100"
            )
        try:
            db_path = Path("/app/telegram_bot/telegram_bot.db")
            if not db_path.exists():
                return {"success": True, "data": {"downloads": [], "stats": {}}}

            import aiosqlite
            async with aiosqlite.connect(str(db_path)) as conn:
                conn.row_factory = aiosqlite.Row

                # Recent downloads
                async with conn.execute(
                    "SELECT * FROM downloads ORDER BY created_at DESC LIMIT ?", (limit,)
                ) as cursor:
                    rows = await cursor.fetchall()
                    downloads = [dict(row) for row in rows]

                # Stats
                async with conn.execute(
                    "SELECT COUNT(*) as total, "
                    "SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) as completed, "
                    "SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) as failed "
                    "FROM downloads"
                ) as cursor:
                    stats_row = await cursor.fetchone()
                    stats = dict(stats_row) if stats_row else {}

                # Total users
                async with conn.execute("SELECT COUNT(*) as total FROM users") as cursor:
                    users_row = await cursor.fetchone()
                    stats["total_users"] = users_row["total"] if users_row else 0

                return {
                    "success": True,
                    "data": {
                        "downloads": downloads,
                        "stats": stats,
                    }
                }
        except Exception as e:
            logger.error(f"Error getting downloads history: {e}")
            return {"success": True, "data": {"downloads": [], "stats": {}}}

    @router.post("/cleanup")
    async def cleanup_temp_files():
        """Force cleanup of all temp files (safety operation)"""
        try:
            temp_dir = Path("/app/telegram_bot/temp")
            if not temp_dir.exists():
                return {"success": True, "message": "لا توجد ملفات للتنظيف", "cleaned": 0}

            cleaned = 0
            for user_dir in list(temp_dir.iterdir()):
                if user_dir.is_dir():
                    shutil.rmtree(user_dir, ignore_errors=True)
                    cleaned += 1

            return {
                "success": True,
                "message": f"✅ تم تنظيف {cleaned} مجلد",
                "cleaned": cleaned,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    return router
