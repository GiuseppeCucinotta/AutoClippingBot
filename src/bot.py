"""
Telegram bot module for handling user commands and orchestrating the workflow.
"""

import os
import logging
import asyncio
from pathlib import Path
from typing import Optional
import re

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters
)

from .downloader import TwitchDownloader
from .video_processor import VideoProcessor
from .youtube_uploader import YouTubeUploader
from .utils import (
    cleanup_old_files,
    sanitize_filename,
    get_disk_usage,
    format_file_size,
    create_timestamp
)

logger = logging.getLogger(__name__)


class ClippingBot:
    """Main bot class that orchestrates the clipping workflow."""

    def __init__(
        self,
        telegram_token: str,
        allowed_chat_id: Optional[int],
        intro_path: str,
        downloads_dir: str,
        processed_dir: str,
        youtube_uploader: YouTubeUploader,
        max_concurrent_jobs: int = 2
    ):
        """
        Initialize the clipping bot.

        Args:
            telegram_token: Telegram bot token
            allowed_chat_id: Only this chat ID can use the bot (None = all chats)
            intro_path: Path to the intro video file
            downloads_dir: Directory for downloaded clips
            processed_dir: Directory for processed videos
            youtube_uploader: Initialized YouTubeUploader instance
            max_concurrent_jobs: Maximum concurrent processing jobs
        """
        self.telegram_token = telegram_token
        self.allowed_chat_id = allowed_chat_id
        self.intro_path = Path(intro_path)
        self.youtube_uploader = youtube_uploader

        # Initialize modules
        self.downloader = TwitchDownloader(downloads_dir)
        self.processor = VideoProcessor(processed_dir)

        # Job management
        self.max_concurrent_jobs = max_concurrent_jobs
        self.active_jobs = 0
        self.job_semaphore = asyncio.Semaphore(max_concurrent_jobs)

        # Application instance (will be set in run())
        self.application = None

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command."""
        welcome_message = (
            "🎬 *AutoClipping Bot*\n\n"
            "I can help you automatically create YouTube clips from Twitch VODs!\n\n"
            "*Usage:*\n"
            "`/clip <VOD_URL> <START-END> <TITLE>`\n\n"
            "*Example:*\n"
            "`/clip https://twitch.tv/videos/12345 01:30:00-01:45:30 Amazing Play`\n\n"
            "*Other commands:*\n"
            "/help - Show this message\n"
            "/status - Check bot status\n"
            "/disk - Check disk usage"
        )
        await update.message.reply_text(welcome_message, parse_mode='Markdown')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        await self.start_command(update, context)

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /status command."""
        status_message = (
            f"🤖 *Bot Status*\n\n"
            f"Active jobs: {self.active_jobs}/{self.max_concurrent_jobs}\n"
            f"Intro file: {'✅' if self.intro_path.exists() else '❌'}\n"
            f"yt-dlp: {'✅' if self.downloader.verify_ytdlp_installed() else '❌'}\n"
            f"ffmpeg: {'✅' if self.processor.verify_ffmpeg_installed() else '❌'}\n"
            f"YouTube API: {'✅' if self.youtube_uploader.verify_authentication() else '❌'}"
        )
        await update.message.reply_text(status_message, parse_mode='Markdown')

    async def disk_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /disk command to show disk usage."""
        downloads_path = str(self.downloader.download_dir)
        processed_path = str(self.processor.processed_dir)

        disk_usage = get_disk_usage('/')

        message = (
            f"💾 *Disk Usage*\n\n"
            f"Total: {disk_usage.get('total_gb', 0):.2f} GB\n"
            f"Used: {disk_usage.get('used_gb', 0):.2f} GB ({disk_usage.get('percent', 0):.1f}%)\n"
            f"Free: {disk_usage.get('free_gb', 0):.2f} GB"
        )
        await update.message.reply_text(message, parse_mode='Markdown')

    async def clip_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Handle /clip command to process a Twitch VOD clip.

        Expected format: /clip <VOD_URL> <START-END> <TITLE>
        Example: /clip https://twitch.tv/videos/12345 00:10:00-00:15:30 "Amazing Play"
        """
        # Check if chat is allowed
        if self.allowed_chat_id and update.effective_chat.id != self.allowed_chat_id:
            await update.message.reply_text("❌ Unauthorized. This bot is private.")
            return

        # Parse command arguments
        if not context.args or len(context.args) < 3:
            await update.message.reply_text(
                "❌ Invalid usage.\n\n"
                "*Usage:* `/clip <VOD_URL> <START-END> <TITLE>`\n"
                "*Example:* `/clip https://twitch.tv/videos/12345 01:30:00-01:45:30 Amazing Play`",
                parse_mode='Markdown'
            )
            return

        vod_url = context.args[0]
        timestamp = context.args[1]
        title = ' '.join(context.args[2:])

        # Validate inputs
        if not self._is_valid_twitch_url(vod_url):
            await update.message.reply_text("❌ Invalid Twitch VOD URL.")
            return

        try:
            self.downloader.parse_timestamp(timestamp)
        except ValueError as e:
            await update.message.reply_text(f"❌ Invalid timestamp format: {e}")
            return

        # Check if intro exists
        if not self.intro_path.exists():
            await update.message.reply_text(
                f"⚠️ Warning: Intro file not found at {self.intro_path}\n"
                "Proceeding without intro..."
            )

        # Submit job
        await update.message.reply_text(
            f"✅ Job accepted!\n\n"
            f"VOD: {vod_url}\n"
            f"Timestamp: {timestamp}\n"
            f"Title: {title}\n\n"
            f"Starting download..."
        )

        # Process in background
        asyncio.create_task(
            self._process_clip_job(
                update=update,
                vod_url=vod_url,
                timestamp=timestamp,
                title=title
            )
        )

    async def _process_clip_job(
        self,
        update: Update,
        vod_url: str,
        timestamp: str,
        title: str
    ) -> None:
        """
        Process a clipping job (download, merge, upload).

        Args:
            update: Telegram update object
            vod_url: Twitch VOD URL
            timestamp: Time range (START-END)
            title: Video title for YouTube
        """
        async with self.job_semaphore:
            self.active_jobs += 1
            try:
                await self._execute_job(update, vod_url, timestamp, title)
            finally:
                self.active_jobs -= 1

    async def _execute_job(
        self,
        update: Update,
        vod_url: str,
        timestamp: str,
        title: str
    ) -> None:
        """Execute the full clipping workflow."""
        chat_id = update.effective_chat.id

        try:
            # Step 1: Download clip
            await self._send_message(chat_id, "⬇️ Downloading clip from Twitch...")

            clip_filename = f"clip_{create_timestamp()}"
            downloaded_clip = await asyncio.to_thread(
                self.downloader.download_clip,
                vod_url,
                timestamp,
                clip_filename
            )

            if not downloaded_clip:
                await self._send_message(chat_id, "❌ Download failed. Check logs for details.")
                return

            await self._send_message(chat_id, "✅ Download completed!")

            # Step 2: Merge with intro (if exists)
            if self.intro_path.exists():
                await self._send_message(chat_id, "🎬 Merging with intro...")

                processed_filename = f"final_{create_timestamp()}"
                final_video = await asyncio.to_thread(
                    self.processor.concatenate_videos,
                    str(self.intro_path),
                    downloaded_clip,
                    processed_filename
                )

                if not final_video:
                    await self._send_message(chat_id, "❌ Video processing failed. Check logs.")
                    return

                await self._send_message(chat_id, "✅ Video processing completed!")
            else:
                # No intro, use downloaded clip directly
                final_video = downloaded_clip
                logger.warning("Skipping intro merge - intro file not found")

            # Step 3: Upload to YouTube
            await self._send_message(chat_id, "📤 Uploading to YouTube...")

            description = f"Clip from {vod_url}\nTimestamp: {timestamp}"

            youtube_url = await asyncio.to_thread(
                self.youtube_uploader.upload_video,
                final_video,
                title,
                description
            )

            if not youtube_url:
                await self._send_message(chat_id, "❌ YouTube upload failed. Check logs.")
                return

            # Step 4: Success!
            await self._send_message(
                chat_id,
                f"✅ *Job completed successfully!*\n\n"
                f"🎥 YouTube URL: {youtube_url}\n"
                f"📹 Title: {title}",
                parse_mode='Markdown'
            )

            logger.info(f"Job completed successfully: {title} -> {youtube_url}")

        except Exception as e:
            logger.error(f"Error processing job: {e}", exc_info=True)
            await self._send_message(
                chat_id,
                f"❌ An error occurred: {str(e)}\n\nCheck logs for details."
            )

    async def _send_message(self, chat_id: int, text: str, **kwargs) -> None:
        """Helper to send messages via the bot."""
        try:
            await self.application.bot.send_message(chat_id=chat_id, text=text, **kwargs)
        except Exception as e:
            logger.error(f"Error sending message: {e}")

    def _is_valid_twitch_url(self, url: str) -> bool:
        """Validate Twitch VOD URL."""
        twitch_patterns = [
            r'https?://(?:www\.)?twitch\.tv/videos/\d+',
            r'https?://(?:www\.)?twitch\.tv/\w+/video/\d+',
        ]
        return any(re.match(pattern, url) for pattern in twitch_patterns)

    def run(self) -> None:
        """Start the bot."""
        logger.info("Starting AutoClipping Bot...")

        # Verify dependencies
        if not self.downloader.verify_ytdlp_installed():
            raise RuntimeError("yt-dlp is not installed or not accessible")

        if not self.processor.verify_ffmpeg_installed():
            raise RuntimeError("ffmpeg is not installed or not accessible")

        if not self.youtube_uploader.authenticate():
            raise RuntimeError("YouTube authentication failed")

        # Build application
        self.application = Application.builder().token(self.telegram_token).build()

        # Register command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(CommandHandler("disk", self.disk_command))
        self.application.add_handler(CommandHandler("clip", self.clip_command))

        # Start bot
        logger.info("Bot is ready and running!")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)
