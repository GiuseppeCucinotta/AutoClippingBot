"""
Main entry point for AutoClippingBot.
"""

import os
import sys
import logging
import threading
import time
from pathlib import Path
from dotenv import load_dotenv

from src.bot import ClippingBot
from src.youtube_uploader import YouTubeUploader
from src.utils import cleanup_old_files


def setup_logging(log_dir: str = "logs", log_file: str = "bot.log") -> None:
    """
    Set up logging configuration.

    Args:
        log_dir: Directory for log files
        log_file: Log file name
    """
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    log_path = log_dir / log_file

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_path),
            logging.StreamHandler(sys.stdout)
        ]
    )


def cleanup_task(downloads_dir: str, processed_dir: str, max_age_hours: int, interval_hours: int) -> None:
    """
    Periodic cleanup task that runs in a background thread.

    Args:
        downloads_dir: Directory containing downloaded clips
        processed_dir: Directory containing processed videos
        max_age_hours: Maximum age of files in hours
        interval_hours: Cleanup interval in hours
    """
    logger = logging.getLogger(__name__)
    max_age_days = max_age_hours / 24

    while True:
        try:
            time.sleep(interval_hours * 3600)  # Convert hours to seconds

            logger.info("Running scheduled cleanup task...")

            # Clean downloads directory
            downloads_deleted = cleanup_old_files(downloads_dir, max_age_days)
            logger.info(f"Deleted {downloads_deleted} old files from downloads directory")

            # Clean processed directory
            processed_deleted = cleanup_old_files(processed_dir, max_age_days)
            logger.info(f"Deleted {processed_deleted} old files from processed directory")

        except Exception as e:
            logger.error(f"Error in cleanup task: {e}")


def main():
    """Main function to start the bot."""
    # Load environment variables
    load_dotenv()

    # Set up logging
    logs_dir = os.getenv('LOGS_DIR', 'logs')
    setup_logging(log_dir=logs_dir)

    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("AutoClippingBot starting...")
    logger.info("=" * 60)

    # Load configuration from environment
    telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
    allowed_chat_id = os.getenv('TELEGRAM_CHAT_ID')

    youtube_secrets_file = os.getenv('YOUTUBE_CLIENT_SECRETS_FILE', 'config/client_secrets.json')
    youtube_creds_file = 'config/youtube_credentials.json'
    youtube_privacy = os.getenv('YOUTUBE_DEFAULT_PRIVACY', 'private')
    youtube_category = os.getenv('YOUTUBE_DEFAULT_CATEGORY', '20')

    intro_path = os.getenv('INTRO_VIDEO_PATH', 'data/intro.mp4')
    downloads_dir = 'data/downloads'
    processed_dir = 'data/processed'

    max_concurrent_jobs = int(os.getenv('MAX_CONCURRENT_JOBS', '2'))

    cleanup_interval = int(os.getenv('CLEANUP_INTERVAL', '24'))
    cleanup_max_age = int(os.getenv('CLEANUP_MAX_AGE', '72'))

    # Validate required configuration
    if not telegram_token:
        logger.error("TELEGRAM_BOT_TOKEN not set in .env file")
        sys.exit(1)

    if not Path(youtube_secrets_file).exists():
        logger.error(f"YouTube client secrets file not found: {youtube_secrets_file}")
        logger.error("Please follow the setup instructions in README.md")
        sys.exit(1)

    # Convert chat ID to integer if set
    if allowed_chat_id:
        try:
            allowed_chat_id = int(allowed_chat_id)
        except ValueError:
            logger.error("TELEGRAM_CHAT_ID must be a valid integer")
            sys.exit(1)

    # Create directories
    Path(downloads_dir).mkdir(parents=True, exist_ok=True)
    Path(processed_dir).mkdir(parents=True, exist_ok=True)

    # Initialize YouTube uploader
    logger.info("Initializing YouTube uploader...")
    youtube_uploader = YouTubeUploader(
        client_secrets_file=youtube_secrets_file,
        credentials_file=youtube_creds_file,
        default_privacy=youtube_privacy,
        default_category=youtube_category,
        default_tags=['Twitch', 'Clip', 'Highlights']
    )

    # Initialize bot
    logger.info("Initializing bot...")
    bot = ClippingBot(
        telegram_token=telegram_token,
        allowed_chat_id=allowed_chat_id,
        intro_path=intro_path,
        downloads_dir=downloads_dir,
        processed_dir=processed_dir,
        youtube_uploader=youtube_uploader,
        max_concurrent_jobs=max_concurrent_jobs
    )

    # Start cleanup task in background thread
    logger.info(f"Starting cleanup task (interval: {cleanup_interval}h, max age: {cleanup_max_age}h)")
    cleanup_thread = threading.Thread(
        target=cleanup_task,
        args=(downloads_dir, processed_dir, cleanup_max_age, cleanup_interval),
        daemon=True
    )
    cleanup_thread.start()

    # Check if intro file exists
    if not Path(intro_path).exists():
        logger.warning(f"Intro file not found at {intro_path}")
        logger.warning("Bot will work without intro. Upload intro.mp4 to data/ directory to enable it.")

    # Run bot
    try:
        bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
