"""
Video processor module for handling ffmpeg operations.
"""

import os
import subprocess
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class VideoProcessor:
    """Handles video processing operations using ffmpeg."""

    def __init__(self, processed_dir: str):
        """
        Initialize the video processor.

        Args:
            processed_dir: Directory where processed videos will be saved
        """
        self.processed_dir = Path(processed_dir)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def concatenate_videos(
        self,
        intro_path: str,
        clip_path: str,
        output_filename: str
    ) -> Optional[str]:
        """
        Concatenate intro and clip videos without re-encoding.

        Uses ffmpeg's concat demuxer with -c copy to avoid re-encoding.
        This assumes intro and clip have identical codecs, resolution, and framerate.

        Args:
            intro_path: Path to the intro video file
            clip_path: Path to the downloaded clip file
            output_filename: Name for the output file (without extension)

        Returns:
            Path to the processed video file, or None if processing failed
        """
        try:
            intro_path = Path(intro_path)
            clip_path = Path(clip_path)

            # Verify input files exist
            if not intro_path.exists():
                logger.error(f"Intro file not found: {intro_path}")
                return None

            if not clip_path.exists():
                logger.error(f"Clip file not found: {clip_path}")
                return None

            logger.info(f"Concatenating {intro_path.name} + {clip_path.name}")

            # Create output path
            output_path = self.processed_dir / f"{output_filename}.mp4"

            # Create temporary concat file
            concat_file = self.processed_dir / f"{output_filename}_concat.txt"

            try:
                # Write concat file with absolute paths
                with open(concat_file, 'w') as f:
                    f.write(f"file '{intro_path.absolute()}'\n")
                    f.write(f"file '{clip_path.absolute()}'\n")

                logger.debug(f"Created concat file: {concat_file}")

                # Build ffmpeg command using concat demuxer with -c copy (no re-encoding)
                command = [
                    "ffmpeg",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", str(concat_file),
                    "-c", "copy",  # Copy streams without re-encoding
                    "-y",  # Overwrite output file if exists
                    str(output_path)
                ]

                logger.debug(f"Executing command: {' '.join(command)}")

                # Execute ffmpeg
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True
                )

                if result.stderr:
                    logger.debug(f"ffmpeg output: {result.stderr}")

                # Verify output file exists
                if output_path.exists():
                    file_size = output_path.stat().st_size
                    logger.info(f"Concatenation completed: {output_path} ({file_size / 1024 / 1024:.2f} MB)")
                    return str(output_path)
                else:
                    logger.error(f"Concatenation completed but file not found: {output_path}")
                    return None

            finally:
                # Clean up temporary concat file
                if concat_file.exists():
                    concat_file.unlink()
                    logger.debug(f"Removed temporary concat file: {concat_file}")

        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg failed with exit code {e.returncode}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            return None
        except Exception as e:
            logger.error(f"Error concatenating videos: {e}")
            return None

    def verify_ffmpeg_installed(self) -> bool:
        """
        Verify that ffmpeg is installed and accessible.

        Returns:
            True if ffmpeg is available, False otherwise
        """
        try:
            result = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                check=True
            )
            version_line = result.stdout.split('\n')[0]
            logger.info(f"ffmpeg version: {version_line}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("ffmpeg is not installed or not accessible")
            return False

    def get_video_info(self, video_path: str) -> Optional[dict]:
        """
        Get basic video information using ffprobe.

        Args:
            video_path: Path to the video file

        Returns:
            Dictionary with video info, or None if failed
        """
        try:
            command = [
                "ffprobe",
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                video_path
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True
            )

            import json
            return json.loads(result.stdout)

        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return None
