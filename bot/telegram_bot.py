"""
Telegram bot for receiving clip commands and coordinating the processing pipeline.
"""
import re
from pathlib import Path
from typing import Optional
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    filters
)

import config
from utils.logger import setup_logger
from services.downloader import TwitchDownloader
from services.video_processor import VideoProcessor
from services.youtube_uploader import YouTubeUploader

logger = setup_logger("TelegramBot")

class ClippingBot:
    """Telegram bot for automated Twitch-to-YouTube clipping."""

    def __init__(self):
        """Initialize the bot and services."""
        self.downloader = TwitchDownloader()
        self.processor = VideoProcessor()
        self.uploader = YouTubeUploader()
        self.app = None

        # Verify required dependencies
        if not self.downloader.verify_ytdlp_installed():
            raise RuntimeError("yt-dlp is not installed")

        if not self.processor.verify_ffmpeg_installed():
            raise RuntimeError("ffmpeg is not installed")

    def build_application(self) -> Application:
        """
        Build and configure the Telegram application.

        Returns:
            Configured Application instance
        """
        # Create the Application
        self.app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

        # Register command handlers
        self.app.add_handler(CommandHandler("start", self.cmd_start))
        self.app.add_handler(CommandHandler("help", self.cmd_help))
        self.app.add_handler(CommandHandler("clip", self.cmd_clip))
        self.app.add_handler(CommandHandler("status", self.cmd_status))

        # Log all errors
        self.app.add_error_handler(self.error_handler)

        logger.info("Telegram bot application configured")
        return self.app

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /start command."""
        welcome_message = (
            "🎬 *AutoClippingBot* ready!\n\n"
            "I can download Twitch VOD segments, add an intro, "
            "and upload them to YouTube automatically.\n\n"
            "Use /help to see available commands."
        )
        await update.message.reply_text(welcome_message, parse_mode="Markdown")

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /help command."""
        help_message = (
            "📖 *Available Commands:*\n\n"
            "/clip <URL> <TIME_RANGE> <TITLE>\n"
            "   Download and upload a Twitch clip\n"
            "   Example: `/clip https://twitch.tv/videos/12345 00:05:30-00:10:45 \"Epic Moment\"`\n\n"
            "/status - Check bot status\n"
            "/help - Show this help message\n\n"
            "*Time Format:* HH:MM:SS or MM:SS\n"
            "*Example:* 01:30:00-01:35:00 or 5:30-10:45"
        )
        await update.message.reply_text(help_message, parse_mode="Markdown")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /status command."""
        status_message = (
            "✅ *Bot Status: Running*\n\n"
            f"yt-dlp: {'✅' if self.downloader.verify_ytdlp_installed() else '❌'}\n"
            f"ffmpeg: {'✅' if self.processor.verify_ffmpeg_installed() else '❌'}\n"
            f"Intro video: {'✅' if config.INTRO_VIDEO_PATH.exists() else '❌'}\n"
            f"Temp directory: {config.TEMP_DIR}"
        )
        await update.message.reply_text(status_message, parse_mode="Markdown")

    async def cmd_clip(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle the /clip command.

        Expected format: /clip <URL> <TIME_RANGE> <TITLE>
        Example: /clip https://twitch.tv/videos/12345 00:05:30-00:10:45 "Epic Moment"
        """
        # Verify authorized chat
        chat_id = str(update.effective_chat.id)
        if config.TELEGRAM_CHAT_ID and chat_id != config.TELEGRAM_CHAT_ID:
            logger.warning(f"Unauthorized clip request from chat_id: {chat_id}")
            await update.message.reply_text("❌ Unauthorized. This bot is private.")
            return

        # Parse command arguments
        try:
            url, time_range, title = self._parse_clip_command(context.args)
        except ValueError as e:
            await update.message.reply_text(
                f"❌ Invalid command format.\n\n{str(e)}\n\n"
                "Use /help for correct usage."
            )
            return

        logger.info(f"Received clip request - URL: {url}, Time: {time_range}, Title: {title}")

        # Send initial feedback
        status_msg = await update.message.reply_text(
            f"✅ *Request received!*\n\n"
            f"📥 Starting download of clip: *{title}*\n"
            f"⏱ Time range: `{time_range}`",
            parse_mode="Markdown"
        )

        try:
            # Step 1: Download the segment
            await status_msg.edit_text(
                f"📥 *Downloading segment...*\n\n"
                f"Clip: *{title}*\n"
                f"Time: `{time_range}`",
                parse_mode="Markdown"
            )

            clip_path = self.downloader.download_segment(url, time_range)
            logger.info(f"Downloaded clip: {clip_path}")

            # Step 2: Process video (add intro)
            await status_msg.edit_text(
                f"🎬 *Processing video...*\n\n"
                f"Adding intro to clip\n"
                f"(No re-encoding - fast!)",
                parse_mode="Markdown"
            )

            final_video = self.processor.add_intro_to_clip(clip_path)
            logger.info(f"Processed video: {final_video}")

            # Step 3: Upload to YouTube
            await status_msg.edit_text(
                f"📤 *Uploading to YouTube...*\n\n"
                f"Title: *{title}*\n"
                f"This may take a few minutes...",
                parse_mode="Markdown"
            )

            description = f"Clip from Twitch VOD\nTime: {time_range}\n\nAutomatically processed by AutoClippingBot"
            youtube_url = self.uploader.upload_video(
                final_video,
                title,
                description=description
            )
            logger.info(f"Uploaded to YouTube: {youtube_url}")

            # Step 4: Success message
            await status_msg.edit_text(
                f"✅ *Upload complete!*\n\n"
                f"🎥 Title: *{title}*\n"
                f"🔗 URL: {youtube_url}\n\n"
                f"Video is now available on YouTube!",
                parse_mode="Markdown"
            )

            # Optional: Clean up processed files immediately
            try:
                clip_path.unlink()
                final_video.unlink()
                logger.info("Cleaned up temporary files")
            except Exception as e:
                logger.warning(f"Failed to clean up temporary files: {e}")

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error processing clip: {error_msg}", exc_info=True)

            await status_msg.edit_text(
                f"❌ *Error processing clip*\n\n"
                f"An error occurred: {error_msg}\n\n"
                f"Please check the logs or try again.",
                parse_mode="Markdown"
            )

    def _parse_clip_command(self, args: list) -> tuple:
        """
        Parse /clip command arguments.

        Args:
            args: List of command arguments

        Returns:
            Tuple of (url, time_range, title)

        Raises:
            ValueError: If arguments are invalid
        """
        if len(args) < 3:
            raise ValueError(
                "Not enough arguments.\n"
                "Expected: /clip <URL> <TIME_RANGE> <TITLE>"
            )

        url = args[0]
        time_range = args[1]
        title = " ".join(args[2:]).strip('"').strip("'")

        # Validate URL
        if not re.match(r'https?://(www\.)?(twitch\.tv|youtube\.com)', url):
            raise ValueError("Invalid URL. Must be a Twitch or YouTube URL.")

        # Validate time range format
        if not re.match(r'^\d{1,2}:\d{2}(:\d{2})?-\d{1,2}:\d{2}(:\d{2})?$', time_range):
            raise ValueError(
                "Invalid time range format.\n"
                "Expected: HH:MM:SS-HH:MM:SS or MM:SS-MM:SS"
            )

        # Validate title
        if not title or len(title) > 100:
            raise ValueError("Title must be between 1 and 100 characters.")

        return url, time_range, title

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors in the telegram bot."""
        logger.error(f"Update {update} caused error {context.error}", exc_info=context.error)

    def run(self) -> None:
        """Start the bot."""
        logger.info("Starting Telegram bot...")
        self.build_application()
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)
