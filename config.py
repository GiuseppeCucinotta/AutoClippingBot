"""
Configuration module for the AutoClippingBot.
Loads environment variables and provides centralized configuration.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = DATA_DIR / "temp"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
TEMP_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Telegram Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# YouTube Configuration
YOUTUBE_CLIENT_SECRETS = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "client_secrets.json")
YOUTUBE_DEFAULT_CATEGORY = os.getenv("YOUTUBE_DEFAULT_CATEGORY", "20")  # Gaming
YOUTUBE_DEFAULT_PRIVACY = os.getenv("YOUTUBE_DEFAULT_PRIVACY", "private")  # private or public

# Video Processing
INTRO_VIDEO_PATH = Path(os.getenv("INTRO_VIDEO_PATH", "data/intro.mp4"))

# Cleanup Configuration
CLEANUP_INTERVAL = int(os.getenv("CLEANUP_INTERVAL", "24"))  # hours
CLEANUP_MAX_AGE = int(os.getenv("CLEANUP_MAX_AGE", "72"))  # hours

# Processing Configuration
MAX_CONCURRENT_JOBS = int(os.getenv("MAX_CONCURRENT_JOBS", "2"))

# Validation
def validate_config():
    """Validate that all required configuration is present."""
    errors = []

    if not TELEGRAM_BOT_TOKEN:
        errors.append("TELEGRAM_BOT_TOKEN is not set")

    if not TELEGRAM_CHAT_ID:
        errors.append("TELEGRAM_CHAT_ID is not set")

    if not Path(YOUTUBE_CLIENT_SECRETS).exists():
        errors.append(f"YouTube client secrets file not found: {YOUTUBE_CLIENT_SECRETS}")

    if not INTRO_VIDEO_PATH.exists():
        errors.append(f"Intro video not found: {INTRO_VIDEO_PATH}")

    return errors
