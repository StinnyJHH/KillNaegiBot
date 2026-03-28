"""
config.py — centralised settings, like application.properties in Spring.

All environment variables are read once here. Every other module imports
from config rather than touching os.environ directly.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # reads .env file into os.environ

# ── Bot ───────────────────────────────────────
TOKEN: str = os.environ.get("DISCORD_TOKEN", "")
if not TOKEN:
    raise ValueError("DISCORD_TOKEN is not set. Add it to your .env file.")

COMMAND_PREFIX: str = os.environ.get("COMMAND_PREFIX", "!")

# ── Team channel naming ───────────────────────
# Team channels will be named "{TEAM_CHANNEL_PREFIX} 1", "{TEAM_CHANNEL_PREFIX} 2", …
TEAM_CHANNEL_PREFIX: str = "Team"