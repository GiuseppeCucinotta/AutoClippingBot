"""
Twitch VOD downloader service using yt-dlp.

Downloads a segment with yt-dlp, then re-encodes it to H264/AAC
at the bitrate that matches the clip's resolution.
"""
import json
import subprocess
from pathlib import Path
from typing import Optional, Tuple

import config
from utils.logger import setup_logger

logger = setup_logger("Downloader")


class TwitchDownloader:
    """Handles downloading specific segments from Twitch VODs."""

    def __init__(self):
        """Initialize the downloader."""
        self.temp_dir = config.TEMP_DIR

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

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
            raise ValueError(
                f"Invalid time range format: {time_range}. "
                "Expected format: 'HH:MM:SS-HH:MM:SS'"
            )

    def download_segment(
        self,
        url: str,
        time_range: str,
        output_path: Optional[str] = None,
    ) -> Path:
        """
        Download a specific segment from a Twitch / YouTube VOD and
        re-encode it to H264/AAC at the appropriate bitrate.

        Args:
            url: VOD URL (Twitch or YouTube)
            time_range: Time range in format "HH:MM:SS-HH:MM:SS"
            output_path: Full path where the encoded file should be saved
                         (optional). When omitted the file is placed in
                         ``config.TEMP_DIR``.

        Returns:
            Path to the re-encoded output file

        Raises:
            RuntimeError: If download or encoding fails
        """
        start_time, end_time = self.parse_time_range(time_range)
        stem = f"extracted_{start_time.replace(':', '')}-{end_time.replace(':', '')}"

        # --- destination path ---
        if output_path is not None:
            final_path = Path(output_path)
            final_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            final_path = self.temp_dir / f"{stem}.mp4"

        # --- raw (pre-encode) temp file ---
        raw_path = self.temp_dir / f"{stem}_raw.mp4"

        # Step 1: download raw segment
        self._download_raw(url, start_time, end_time, raw_path)

        # Step 2: detect resolution and pick bitrate
        height = self._probe_height(raw_path)
        video_bitrate = self._pick_bitrate(height)
        logger.info(f"Detected height {height}p → bitrate {video_bitrate}")

        # Step 3: re-encode to H264 / AAC
        try:
            self._reencode(raw_path, final_path, video_bitrate)
        finally:
            # Always remove raw temp file
            if raw_path.exists():
                raw_path.unlink()

        return final_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _download_raw(
        self,
        url: str,
        start_time: str,
        end_time: str,
        output_path: Path,
    ) -> None:
        """Download a segment with yt-dlp (no re-encoding)."""
        cmd = [
            "yt-dlp",
            "--download-sections", f"*{start_time}-{end_time}",
            "-f", "best",
            "-o", str(output_path),
            url,
        ]
        logger.info(f"Downloading segment ({start_time} → {end_time}) from {url}")
        logger.debug(f"yt-dlp command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
            )
            logger.debug(f"yt-dlp output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            logger.error(f"yt-dlp failed: {e.stderr}")
            raise RuntimeError(f"Failed to download segment: {e.stderr}")

        if not output_path.exists():
            raise RuntimeError("Download completed but output file not found")

        size_mb = output_path.stat().st_size / 1024 / 1024
        logger.info(f"Raw segment downloaded: {output_path.name} ({size_mb:.2f} MB)")

    def _probe_height(self, video_path: Path) -> int:
        """
        Return the video height in pixels using ffprobe.
        Falls back to 1080 if probing fails.
        """
        cmd = [
            "ffprobe",
            "-v", "quiet",
            "-print_format", "json",
            "-show_streams",
            "-select_streams", "v:0",
            str(video_path),
        ]
        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(result.stdout)
            height = int(data["streams"][0]["height"])
            return height
        except Exception as e:
            logger.warning(f"ffprobe failed ({e}), defaulting to 1080p bitrate")
            return 1080

    def _pick_bitrate(self, height: int) -> str:
        """
        Select the target video bitrate based on clip height.

        Mapping (config.RESOLUTION_BITRATE_MAP):
            ≥1080p → 4M
             720p  → 2M
             ≤360p → 600K
        """
        for threshold in sorted(config.RESOLUTION_BITRATE_MAP.keys(), reverse=True):
            if height >= threshold:
                return config.RESOLUTION_BITRATE_MAP[threshold]
        # Below smallest threshold → use the lowest bitrate entry
        lowest_key = min(config.RESOLUTION_BITRATE_MAP.keys())
        return config.RESOLUTION_BITRATE_MAP[lowest_key]

    def _reencode(
        self,
        input_path: Path,
        output_path: Path,
        video_bitrate: str,
    ) -> None:
        """
        Re-encode a video file to H264/AAC with the specified video bitrate.

        Args:
            input_path: Source video file
            output_path: Destination file
            video_bitrate: Target video bitrate string, e.g. "4M" or "600K"
        """
        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            # Video codec
            "-c:v", "libx264",
            "-b:v", video_bitrate,
            "-preset", "fast",
            # Audio codec
            "-c:a", "aac",
            "-b:a", "192k",
            # Misc
            "-movflags", "+faststart",
            "-y",  # overwrite output
            str(output_path),
        ]
        logger.info(f"Re-encoding: {input_path.name} → {output_path.name} "
                    f"(H264 @ {video_bitrate}, AAC @ 192k)")
        logger.debug(f"ffmpeg command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True,
            )
            logger.debug(f"ffmpeg output: {result.stderr}")
        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg re-encode failed: {e.stderr}")
            raise RuntimeError(f"Failed to re-encode segment: {e.stderr}")

        size_mb = output_path.stat().st_size / 1024 / 1024
        logger.info(f"Re-encode complete: {output_path.name} ({size_mb:.2f} MB)")

    # ------------------------------------------------------------------
    # Dependency checks
    # ------------------------------------------------------------------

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
                check=True,
            )
            logger.info(f"yt-dlp version: {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("yt-dlp is not installed or not in PATH")
            return False
