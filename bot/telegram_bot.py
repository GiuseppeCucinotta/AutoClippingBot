"""
Telegram bot for receiving clip commands and coordinating the processing pipeline.
"""
import re
import asyncio
from pathlib import Path
from typing import Optional
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

import config
from utils.logger import setup_logger
from services.downloader import TwitchDownloader
from services.video_processor import VideoProcessor

logger = setup_logger("TelegramBot")

# Telegram file size limit for documents (50 MB)
TELEGRAM_MAX_FILE_SIZE_MB = 50


class ClippingBot:
    """Telegram bot for automated Twitch VOD clipping."""

    def __init__(self):
        """Initialize the bot and services."""
        self.downloader = TwitchDownloader()
        self.processor = VideoProcessor()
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
        self.app = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()

        # Register command handlers
        self.app.add_handler(CommandHandler("start", self.cmd_start))
        self.app.add_handler(CommandHandler("help", self.cmd_help))
        self.app.add_handler(CommandHandler("status", self.cmd_status))
        self.app.add_handler(CommandHandler("download", self.cmd_download))

        # /clip is kept but currently disabled
        self.app.add_handler(CommandHandler("clip", self.cmd_clip_disabled))

        # Log all errors
        self.app.add_error_handler(self.error_handler)

        logger.info("Telegram bot application configured")
        return self.app

    # ------------------------------------------------------------------
    # Standard commands
    # ------------------------------------------------------------------

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /start command."""
        welcome_message = (
            "🎬 *AutoClippingBot* ready!\n\n"
            "I can download Twitch VOD segments and send them directly to this chat.\n\n"
            "Use /help to see available commands."
        )
        await update.message.reply_text(welcome_message, parse_mode="Markdown")

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /help command."""
        help_message = (
            "📖 *Available Commands:*\n\n"
            "*/download* `<URL> <START-END> [PATH]`\n"
            "   Download a VOD segment and receive it as a file\n"
            "   • `URL` — Twitch or YouTube VOD URL\n"
            "   • `START-END` — Time range, e.g. `01:30:00-01:35:00`\n"
            "   • `PATH` — _(optional)_ custom output path; omit to use the default temp directory\n"
            "   Example: `/download https://twitch.tv/videos/12345 00:05:30-00:10:45`\n\n"
            "/status — Check bot status\n"
            "/help — Show this help message\n\n"
            "⏸ */clip* is currently disabled — coming soon!\n\n"
            "*Time format:* `HH:MM:SS` or `MM:SS`"
        )
        await update.message.reply_text(help_message, parse_mode="Markdown")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /status command."""
        status_message = (
            "✅ *Bot Status: Running*\n\n"
            f"yt-dlp: {'✅' if self.downloader.verify_ytdlp_installed() else '❌'}\n"
            f"ffmpeg: {'✅' if self.processor.verify_ffmpeg_installed() else '❌'}\n"
            f"Temp directory: `{config.TEMP_DIR}`"
        )
        await update.message.reply_text(status_message, parse_mode="Markdown")

    # ------------------------------------------------------------------
    # /download command
    # ------------------------------------------------------------------

    async def cmd_download(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle the /download command.

        Expected format: /download <URL> <TIME_RANGE> [PATH]
        Example: /download https://twitch.tv/videos/12345 00:05:30-00:10:45
        Example: /download https://twitch.tv/videos/12345 00:05:30-00:10:45 /tmp/myclip.mp4
        """
        # Verify authorized chat
        chat_id = str(update.effective_chat.id)
        if config.TELEGRAM_CHAT_ID and chat_id != config.TELEGRAM_CHAT_ID:
            logger.warning(f"Unauthorized download request from chat_id: {chat_id}")
            await update.message.reply_text("❌ Unauthorized. This bot is private.")
            return

        # Parse arguments
        try:
            url, time_range, output_path = self._parse_download_command(context.args)
        except ValueError as e:
            await update.message.reply_text(
                f"❌ Invalid command format.\n\n{str(e)}\n\n"
                "Use /help for correct usage."
            )
            return

        logger.info(f"Download request — URL: {url}, Time: {time_range}, Path: {output_path}")

        status_msg = await update.message.reply_text(
            f"📥 *Downloading segment…*\n\n"
            f"⏱ Time range: `{time_range}`",
            parse_mode="Markdown"
        )

        clip_path: Optional[Path] = None
        try:
            # Download the segment
            clip_path = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.downloader.download_segment(url, time_range, output_path)
            )
            logger.info(f"Downloaded clip: {clip_path}")

            file_size_mb = clip_path.stat().st_size / 1024 / 1024

            if file_size_mb > TELEGRAM_MAX_FILE_SIZE_MB:
                await status_msg.edit_text(
                    f"⚠️ *File too large to send via Telegram*\n\n"
                    f"Size: `{file_size_mb:.1f} MB` (limit: {TELEGRAM_MAX_FILE_SIZE_MB} MB)\n"
                    f"Saved locally at: `{clip_path}`",
                    parse_mode="Markdown"
                )
                return

            await status_msg.edit_text(
                f"📤 *Uploading to chat…*\n\n"
                f"Size: `{file_size_mb:.1f} MB`",
                parse_mode="Markdown"
            )

            # Send file
            with open(clip_path, "rb") as video_file:
                await update.message.reply_document(
                    document=video_file,
                    filename=clip_path.name,
                    caption=(
                        f"🎬 Clip ready!\n"
                        f"⏱ `{time_range}`"
                    ),
                    parse_mode="Markdown"
                )

            await status_msg.delete()
            logger.info(f"Sent clip to chat: {clip_path.name}")

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error during download: {error_msg}", exc_info=True)
            await status_msg.edit_text(
                f"❌ *Download failed*\n\n"
                f"`{error_msg}`\n\n"
                "Please check the URL and time range, then try again.",
                parse_mode="Markdown"
            )
        finally:
            # Clean up only when no custom path was requested (temp files)
            if clip_path and clip_path.exists() and output_path is None:
                try:
                    clip_path.unlink()
                    logger.info(f"Cleaned up temp file: {clip_path}")
                except Exception as cleanup_err:
                    logger.warning(f"Failed to clean up temp file: {cleanup_err}")

    def _parse_download_command(self, args: list) -> tuple:
        """
        Parse /download command arguments.

        Args:
            args: List of command arguments

        Returns:
            Tuple of (url, time_range, output_path)
            output_path is None when not provided (uses default temp dir)

        Raises:
            ValueError: If arguments are invalid
        """
        if not args or len(args) < 2:
            raise ValueError(
                "Not enough arguments.\n"
                "Expected: `/download <URL> <START-END> [PATH]`"
            )

        url = args[0]
        time_range = args[1]
        output_path = args[2] if len(args) >= 3 else None

        # Validate URL
        if not re.match(r'https?://(www\.)?(twitch\.tv|youtube\.com|youtu\.be)', url):
            raise ValueError("Invalid URL. Must be a Twitch or YouTube URL.")

        # Validate time range format
        if not re.match(r'^\d{1,2}:\d{2}(:\d{2})?-\d{1,2}:\d{2}(:\d{2})?$', time_range):
            raise ValueError(
                "Invalid time range format.\n"
                "Expected: `HH:MM:SS-HH:MM:SS` or `MM:SS-MM:SS`"
            )

        return url, time_range, output_path

    # ------------------------------------------------------------------
    # /clip — disabled, kept for future use
    # ------------------------------------------------------------------

    async def cmd_clip_disabled(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        /clip is currently disabled.
        The upload pipeline will be wired up when the destination platform is decided.
        """
        await update.message.reply_text(
            "⏸ */clip* is currently disabled.\n\n"
            "The upload feature is being reworked. Stay tuned!",
            parse_mode="Markdown"
        )

    # NOTE: The original /clip implementation is preserved below for reference.
    # It will be re-enabled and adapted once the upload destination is confirmed.
    #
    # async def cmd_clip(self, update, context):
    #     url, time_range, title = self._parse_clip_command(context.args)
    #     clip_path = self.downloader.download_segment(url, time_range)
    #     final_video = self.processor.add_intro_to_clip(clip_path)
    #     youtube_url = self.uploader.upload_video(final_video, title, ...)
    #     await update.message.reply_text(f"✅ Uploaded: {youtube_url}")

    # ------------------------------------------------------------------
    # Error handler
    # ------------------------------------------------------------------

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors in the telegram bot."""
        logger.error(f"Update {update} caused error {context.error}", exc_info=context.error)

    def run(self) -> None:
        """Start the bot."""
        logger.info("Starting Telegram bot...")
        self.build_application()
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)
