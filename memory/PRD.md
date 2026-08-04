# PRD - Telegram Bot Dashboard

## Original Problem
User needs a comprehensive Dashboard to manage a Telegram Bot (video/audio downloader) with:
1. Bot Management (name, description, image, token) with direct Telegram API integration
2. System Monitoring (services, resources, active downloads)
3. Multi-user temporary download system (no permanent storage)
4. Bot avatar fetch from Telegram API and display as circular avatar

## Architecture
- **Backend**: FastAPI + MongoDB (`/app/backend/`)
  - `server.py` — Main server, includes routers
  - `bot_management.py` — Bot config CRUD + Telegram API integration
  - `monitoring.py` — System/services/downloads monitoring
- **Frontend**: React + Tailwind + Sonner (`/app/frontend/`)
  - `src/App.js` — Routes with Sidebar layout
  - `src/components/Sidebar.jsx` — Navigation sidebar
  - `src/pages/BotManagement.jsx` — Bot management page (avatar + form)
  - `src/pages/Monitoring.jsx` — Monitoring dashboard
- **Telegram Bot**: Python standalone (`/app/telegram_bot/`)
  - Uses `python-telegram-bot`, `yt-dlp`, `FFmpeg`
  - Modular structure (handlers/services/database/cache/utils)
  - Loads token from `.env` OR MongoDB (Dashboard's config)
  - Temporary storage per user/session, auto-cleanup

## What's Implemented

### 2026-08-03
- Standalone Telegram Bot skeleton (video/audio download from multiple platforms via yt-dlp)
- Bot Management Dashboard v1 (config CRUD, Telegram API sync, image upload)

### 2026-08-04
- **Bot Avatar Integration**: Fetch bot's real profile photo from Telegram via `getUserProfilePhotos + getFile + download` → base64 data URL
- **Circular Avatar Display**: Bot photo shown as circular avatar with live status dot
- **Auto-Fetch**: When a valid token is typed (debounced 900ms), all bot info + avatar auto-populate form
- **Bot Info Panel**: Shows Bot ID, Username, capabilities (can_join_groups, can_read_all_group_messages, supports_inline_queries)
- **Save/Update Flow**: "تحديث" button pushes name/description/short_description changes to Telegram
- **Sync from Telegram**: Pulls latest name/description/avatar from Telegram
- **Monitoring Dashboard**: 
  - Services status (backend/frontend/mongodb + control: start/stop/restart)
  - System resources (memory %, disk %)
  - Active downloads (from temp folder scan)
  - Downloads history (from bot's SQLite)
  - Force cleanup temp files
  - Auto-refresh every 10s
- **Sidebar Navigation**: Between Bot Management & Monitoring pages
- **MongoDB Token Fallback**: telegram_bot/main.py now loads BOT_TOKEN from MongoDB if .env is empty

## Backlog / Future
- P1: Bot commands manager (setMyCommands)
- P1: User statistics/charts (recharts) — top users, downloads by platform
- P2: Real-time WebSocket updates for monitoring instead of polling
- P2: Bot logs viewer inside Dashboard
- P2: Multi-bot support (multiple tokens/configs)
- P3: Rate limiting configuration UI
- P3: Export/import bot config
