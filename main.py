"""
Main entry point for AutoClippingBot.
"""

import os
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

from bot.telegram_bot import ClippingBot
from utils.logger import setup_logger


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


logger = setup_logger("Main")


def main():
    """Main function to start the bot."""
    # Load environment variables
    load_dotenv()

    # Set up logging
    logs_dir = os.getenv('LOGS_DIR', 'logs')
    setup_logging(log_dir=logs_dir)

    logger.info("=" * 60)
    logger.info("AutoClippingBot starting...")
    logger.info("=" * 60)

    # Validate required configuration
    if not os.getenv('TELEGRAM_BOT_TOKEN'):
        logger.error("TELEGRAM_BOT_TOKEN not set in .env file")
        sys.exit(1)

    # Initialize and run bot
    try:
        bot = ClippingBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
