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

# YouTube Configuration (kept for future use)
YOUTUBE_CLIENT_SECRETS = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "config/client_secrets.json")
YOUTUBE_DEFAULT_CATEGORY = os.getenv("YOUTUBE_DEFAULT_CATEGORY", "20")  # Gaming
YOUTUBE_DEFAULT_PRIVACY = os.getenv("YOUTUBE_DEFAULT_PRIVACY", "private")  # private or public

# Video Encoding
VIDEO_CODEC = os.getenv("VIDEO_CODEC", "h264")       # libx264 encoder alias
AUDIO_CODEC = os.getenv("AUDIO_CODEC", "aac")

# Video bitrate per resolution (in Mbit/s).
# yt-dlp selects the best available quality; the downloaded file is then
# re-encoded to these specs via ffmpeg post-processing.
VIDEO_BITRATE_1080P = os.getenv("VIDEO_BITRATE_1080P", "4M")   # 4 Mbps
VIDEO_BITRATE_720P  = os.getenv("VIDEO_BITRATE_720P",  "2M")   # 2 Mbps
VIDEO_BITRATE_360P  = os.getenv("VIDEO_BITRATE_360P",  "600K") # 0.6 Mbps

# Resolution -> bitrate lookup used by the downloader
RESOLUTION_BITRATE_MAP: dict = {
    2160: VIDEO_BITRATE_1080P,  # treat 4K as 1080p cap
    1080: VIDEO_BITRATE_1080P,
    720:  VIDEO_BITRATE_720P,
    360:  VIDEO_BITRATE_360P,
}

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

    return errors
