#!/usr/bin/env python3
"""
Quick Setup Script
Helps configure the bot with BOT_TOKEN
"""

import os
from pathlib import Path


def main():
    print("="*60)
    print("       Telegram Video Downloader Bot - Quick Setup")
    print("="*60)
    print()
    
    env_file = Path(".env")
    
    # Check if .env exists
    if not env_file.exists():
        print("Creating .env file from template...")
        with open(".env.example", "r") as src:
            content = src.read()
        with open(".env", "w") as dst:
            dst.write(content)
        print("✅ .env file created")
    else:
        print("ℹ️  .env file already exists")
    
    print()
    print("To get your BOT_TOKEN:")
    print("1. Open Telegram and search for @BotFather")
    print("2. Send /newbot command")
    print("3. Follow instructions to create your bot")
    print("4. Copy the token you receive")
    print()
    
    token = input("Enter your BOT_TOKEN (or press Enter to skip): ").strip()
    
    if token:
        # Update .env file
        with open(".env", "r") as f:
            lines = f.readlines()
        
        with open(".env", "w") as f:
            for line in lines:
                if line.startswith("BOT_TOKEN="):
                    f.write(f"BOT_TOKEN={token}\n")
                else:
                    f.write(line)
        
        print()
        print("✅ BOT_TOKEN saved to .env file")
        print()
        print("Setup complete! You can now run the bot:")
        print("  python3 main.py")
        print()
    else:
        print()
        print("⚠️  Skipped token setup")
        print("Please manually edit .env file and add your BOT_TOKEN")
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
