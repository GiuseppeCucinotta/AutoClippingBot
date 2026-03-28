"""
Twitch VOD downloader service using yt-dlp.
"""
import subprocess
from pathlib import Path
from typing import Tuple
import config
from utils.logger import setup_logger

logger = setup_logger("Downloader")

class TwitchDownloader:
    """Handles downloading specific segments from Twitch VODs."""

    def __init__(self):
        """Initialize the downloader."""
        self.temp_dir = config.TEMP_DIR

    def parse_time_range(self, time_range: str) -> Tuple[str, str]:
        """
        Parse time range string into start and end times.

        Args:
            time_range: Time range in format "HH:MM:SS-HH:MM:SS" or "MM:SS-MM:SS"

        Returns:
            Tuple of (start_time, end_time)
        """
        try:
            start, end = time_range.split("-")
            return start.strip(), end.strip()
        except ValueError:
            raise ValueError(f"Invalid time range format: {time_range}. Expected format: 'HH:MM:SS-HH:MM:SS'")

    def download_segment(self, url: str, time_range: str, output_filename: str = None) -> Path:
        """
        Download a specific segment from a Twitch VOD.

        Args:
            url: Twitch VOD URL
            time_range: Time range in format "HH:MM:SS-HH:MM:SS"
            output_filename: Custom output filename (optional)

        Returns:
            Path to the downloaded file

        Raises:
            RuntimeError: If download fails
        """
        start_time, end_time = self.parse_time_range(time_range)

        if output_filename is None:
            output_filename = f"extracted_{start_time.replace(':', '')}-{end_time.replace(':', '')}.mp4"

        output_path = self.temp_dir / output_filename

        logger.info(f"Downloading segment from {url} ({start_time} to {end_time})")

        # yt-dlp command with download-sections for precise segment extraction
        cmd = [
            "yt-dlp",
            "--download-sections",
            f"*{start_time}-{end_time}",
            "-f", "best",
            "-o", str(output_path),
            url
        ]

        try:
            logger.debug(f"Running command: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True
            )
            logger.debug(f"yt-dlp output: {result.stdout}")

            if not output_path.exists():
                raise RuntimeError("Download completed but output file not found")

            file_size = output_path.stat().st_size / 1024 / 1024  # MB
            logger.info(f"Successfully downloaded segment: {output_path.name} ({file_size:.2f} MB)")

            return output_path

        except subprocess.CalledProcessError as e:
            logger.error(f"yt-dlp failed: {e.stderr}")
            raise RuntimeError(f"Failed to download segment: {e.stderr}")
        except Exception as e:
            logger.error(f"Unexpected error during download: {e}")
            raise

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
            logger.info(f"yt-dlp version: {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("yt-dlp is not installed or not in PATH")
            return False
