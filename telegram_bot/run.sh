#!/bin/bash
# Script to run the Telegram bot

cd "$(dirname "$0")"

echo "Starting Telegram Video Downloader Bot..."
echo "========================================"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found!"
    echo "Please copy .env.example to .env and add your BOT_TOKEN"
    exit 1
fi

# Check if BOT_TOKEN is set
BOT_TOKEN=$(grep "^BOT_TOKEN=" .env | cut -d '=' -f2)
if [ -z "$BOT_TOKEN" ]; then
    echo "Error: BOT_TOKEN not set in .env file!"
    echo "Please get a token from @BotFather and add it to .env"
    exit 1
fi

# Check if ffmpeg is installed
if ! command -v ffmpeg &> /dev/null; then
    echo "Warning: FFmpeg not found!"
    echo "Some features may not work. Please install FFmpeg:"
    echo "  apt-get install ffmpeg (Debian/Ubuntu)"
    echo "  yum install ffmpeg (CentOS/RHEL)"
    echo ""
fi

# Create necessary directories
mkdir -p temp logs

# Run the bot
python3 main.py
