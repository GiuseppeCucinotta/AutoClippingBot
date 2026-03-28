"""
Downloader module for handling Twitch VOD downloads using yt-dlp.
"""

import os
import subprocess
import logging
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class TwitchDownloader:
    """Handles downloading specific segments from Twitch VODs using yt-dlp."""

    def __init__(self, download_dir: str, video_format: str = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"):
        """
        Initialize the downloader.

        Args:
            download_dir: Directory where downloaded clips will be saved
            video_format: yt-dlp format string for video quality selection
        """
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.video_format = video_format

    def parse_timestamp(self, timestamp: str) -> Tuple[str, str]:
        """
        Parse timestamp string into start and end times.

        Args:
            timestamp: String in format "HH:MM:SS-HH:MM:SS" or "MM:SS-MM:SS"

        Returns:
            Tuple of (start_time, end_time) as strings

        Raises:
            ValueError: If timestamp format is invalid
        """
        if '-' not in timestamp:
            raise ValueError(f"Invalid timestamp format: {timestamp}. Expected format: 'START-END'")

        parts = timestamp.split('-')
        if len(parts) != 2:
            raise ValueError(f"Invalid timestamp format: {timestamp}. Expected format: 'START-END'")

        start_time, end_time = parts[0].strip(), parts[1].strip()

        # Validate format (accepts HH:MM:SS or MM:SS)
        for time_str in [start_time, end_time]:
            time_parts = time_str.split(':')
            if len(time_parts) not in [2, 3]:
                raise ValueError(f"Invalid time format: {time_str}. Expected HH:MM:SS or MM:SS")

        return start_time, end_time

    def download_clip(self, vod_url: str, timestamp: str, output_filename: str) -> Optional[str]:
        """
        Download a specific clip from a Twitch VOD.

        Args:
            vod_url: URL of the Twitch VOD
            timestamp: Time range in format "START-END" (e.g., "00:10:00-00:15:30")
            output_filename: Name for the output file (without extension)

        Returns:
            Path to the downloaded file, or None if download failed

        Raises:
            ValueError: If timestamp format is invalid
        """
        try:
            start_time, end_time = self.parse_timestamp(timestamp)
            logger.info(f"Downloading clip from {vod_url} ({start_time} to {end_time})")

            # Construct output path
            output_path = self.download_dir / f"{output_filename}.mp4"

            # Build yt-dlp command
            # Using --download-sections to extract only the requested segment
            command = [
                "yt-dlp",
                "--download-sections",
                f"*{start_time}-{end_time}",
                "-f", self.video_format,
                "-o", str(output_path),
                "--no-playlist",
                "--no-warnings",
                vod_url
            ]

            logger.debug(f"Executing command: {' '.join(command)}")

            # Execute yt-dlp
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True
            )

            if result.stdout:
                logger.debug(f"yt-dlp output: {result.stdout}")

            if output_path.exists():
                logger.info(f"Download completed: {output_path}")
                return str(output_path)
            else:
                logger.error(f"Download completed but file not found: {output_path}")
                return None

        except subprocess.CalledProcessError as e:
            logger.error(f"yt-dlp failed with exit code {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            return None
        except Exception as e:
            logger.error(f"Error downloading clip: {e}")
            return None

    def verify_ytdlp_installed(self) -> bool:
        """
        Verify that yt-dlp is installed and accessible.

        Returns:
            True if yt-dlp is available, False otherwise
        """
        try:
            result = subprocess.run(
                ["yt-dlp", "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            version = result.stdout.strip()
            logger.info(f"yt-dlp version: {version}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("yt-dlp is not installed or not accessible")
            return False
