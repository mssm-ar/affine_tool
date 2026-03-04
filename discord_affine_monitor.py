#!/usr/bin/env python3
"""
Discord Bot for Monitoring New Affine Models on HuggingFace

Monitors HuggingFace for newly created models that start with "Affine" or "affine"
and sends notifications to a Discord channel.

Usage:
    python3 discord_affine_monitor.py

Requirements:
    - discord.py
    - requests
    - Set DISCORD_BOT_TOKEN and DISCORD_CHANNEL_ID environment variables
"""

import os
import time
import json
import requests
import asyncio
from datetime import datetime, timedelta
from typing import Set, Optional
from pathlib import Path

try:
    import discord
    from discord.ext import tasks
except ImportError:
    print("❌ discord.py not installed. Install with: pip install discord.py")
    exit(1)


# Configuration
DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
DISCORD_CHANNEL_ID = int(os.getenv('DISCORD_CHANNEL_ID', '0'))
CHECK_INTERVAL = 300  # Check every 5 minutes (300 seconds)
HF_API_BASE = "https://huggingface.co/api"
STATE_FILE = Path(__file__).parent / "affine_monitor_state.json"
LOOKBACK_HOURS = 24  # Only check models created in last 24 hours


class AffineModelMonitor:
    """Monitor for new Affine models on HuggingFace."""
    
    def __init__(self):
        self.seen_models: Set[str] = self.load_state()
        self.last_check_time = datetime.now() - timedelta(hours=LOOKBACK_HOURS)
        
    def load_state(self) -> Set[str]:
        """Load previously seen models from state file."""
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, 'r') as f:
                    data = json.load(f)
                    return set(data.get('seen_models', []))
            except Exception as e:
                print(f"⚠️  Error loading state: {e}")
        return set()
    
    def save_state(self):
        """Save seen models to state file."""
        try:
            data = {
                'seen_models': list(self.seen_models),
                'last_check': datetime.now().isoformat()
            }
            with open(STATE_FILE, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"⚠️  Error saving state: {e}")
    
    def fetch_recent_models(self, limit: int = 100) -> list:
        """Fetch recently created models from HuggingFace API."""
        try:
            # Fetch models sorted by recently created
            url = f"{HF_API_BASE}/models"
            params = {
                'sort': 'createdAt',  # Sort by creation date
                'direction': '-1',    # Descending (newest first)
                'limit': limit
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"⚠️  HF API returned {response.status_code}")
                return []
        except Exception as e:
            print(f"⚠️  Error fetching models: {e}")
            return []
    
    def is_affine_model(self, model_name: str) -> bool:
        """Check if model name starts with 'Affine' or 'affine'."""
        parts = model_name.split('/')
        if len(parts) < 2:
            return False
        model_part = parts[1]  # Get the model name part (after username/)
        return model_part.startswith('Affine') or model_part.startswith('affine')
    
    def get_model_info(self, model_id: str) -> Optional[dict]:
        """Get detailed information about a model."""
        try:
            url = f"{HF_API_BASE}/models/{model_id}"
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"⚠️  Error fetching model info for {model_id}: {e}")
        return None
    
    def check_for_new_models(self) -> list:
        """Check for new Affine models and return list of new ones."""
        print(f"🔍 Checking for new Affine models... (last check: {self.last_check_time})")
        
        models = self.fetch_recent_models(limit=100)
        new_models = []
        
        for model in models:
            model_id = model.get('id', '')
            if not model_id:
                continue
            
            # Check if it's an Affine model
            if not self.is_affine_model(model_id):
                continue
            
            # Check if we've seen it before
            if model_id in self.seen_models:
                continue
            
            # Check creation time (only process models from last 24 hours)
            created_at = model.get('createdAt')
            if created_at:
                try:
                    created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    if created_time < self.last_check_time:
                        continue
                except:
                    pass
            
            # Get detailed model info
            model_info = self.get_model_info(model_id)
            if model_info:
                new_models.append({
                    'id': model_id,
                    'author': model.get('author', 'unknown'),
                    'created_at': model.get('createdAt', 'unknown'),
                    'downloads': model_info.get('downloads', 0),
                    'likes': model_info.get('likes', 0),
                    'tags': model_info.get('tags', []),
                    'model_info': model_info
                })
                
                # Mark as seen
                self.seen_models.add(model_id)
        
        self.last_check_time = datetime.now()
        self.save_state()
        
        return new_models
    
    def format_model_message(self, model: dict) -> str:
        """Format a Discord message for a new model."""
        model_id = model['id']
        author = model['author']
        created_at = model['created_at']
        downloads = model.get('downloads', 0)
        likes = model.get('likes', 0)
        tags = model.get('tags', [])
        
        # Format creation time
        try:
            created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            time_str = created_time.strftime('%Y-%m-%d %H:%M:%S UTC')
        except:
            time_str = created_at
        
        # Build message
        message = f"🚀 **New Affine Model Detected!**\n\n"
        message += f"**Model:** `{model_id}`\n"
        message += f"**Author:** {author}\n"
        message += f"**Created:** {time_str}\n"
        message += f"**Downloads:** {downloads:,}\n"
        message += f"**Likes:** {likes}\n"
        
        if tags:
            tag_str = ', '.join(tags[:5])  # Show first 5 tags
            message += f"**Tags:** {tag_str}\n"
        
        message += f"\n🔗 **Link:** https://huggingface.co/{model_id}\n"
        
        return message


class AffineMonitorBot(discord.Client):
    """Discord bot for monitoring Affine models."""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.monitor = AffineModelMonitor()
        self.channel = None
    
    async def setup_hook(self):
        """Setup bot when it starts."""
        self.check_models.start()
        print("✅ Bot setup complete")
    
    async def on_ready(self):
        """Called when bot is ready."""
        print(f"✅ Bot logged in as {self.user}")
        
        # Get the channel
        if DISCORD_CHANNEL_ID:
            self.channel = self.get_channel(DISCORD_CHANNEL_ID)
            if self.channel:
                print(f"✅ Monitoring channel: {self.channel.name}")
            else:
                print(f"⚠️  Channel ID {DISCORD_CHANNEL_ID} not found!")
        else:
            print("⚠️  DISCORD_CHANNEL_ID not set!")
    
    @tasks.loop(seconds=CHECK_INTERVAL)
    async def check_models(self):
        """Periodically check for new models."""
        if not self.channel:
            return
        
        try:
            new_models = self.monitor.check_for_new_models()
            
            if new_models:
                print(f"✅ Found {len(new_models)} new Affine model(s)!")
                for model in new_models:
                    message = self.monitor.format_model_message(model)
                    await self.channel.send(message)
                    await asyncio.sleep(1)  # Rate limit protection
            else:
                print("ℹ️  No new Affine models found")
                
        except Exception as e:
            print(f"❌ Error checking models: {e}")
            import traceback
            traceback.print_exc()
    
    @check_models.before_loop
    async def before_check_models(self):
        """Wait until bot is ready before starting checks."""
        await self.wait_until_ready()
        # Do an initial check after 10 seconds
        await asyncio.sleep(10)


def main():
    """Main entry point."""
    print("=" * 60)
    print("🤖 Affine Model Monitor Discord Bot")
    print("=" * 60)
    
    # Check configuration
    if not DISCORD_BOT_TOKEN:
        print("❌ ERROR: DISCORD_BOT_TOKEN environment variable not set!")
        print("   Set it with: export DISCORD_BOT_TOKEN='your_token_here'")
        exit(1)
    
    if not DISCORD_CHANNEL_ID:
        print("⚠️  WARNING: DISCORD_CHANNEL_ID not set!")
        print("   Set it with: export DISCORD_CHANNEL_ID='your_channel_id'")
        print("   Bot will start but won't send messages until channel is set")
    
    print(f"✅ Check interval: {CHECK_INTERVAL} seconds ({CHECK_INTERVAL//60} minutes)")
    print(f"✅ State file: {STATE_FILE}")
    print()
    
    # Create and run bot
    bot = AffineMonitorBot()
    try:
        bot.run(DISCORD_BOT_TOKEN)
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"❌ Bot error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
