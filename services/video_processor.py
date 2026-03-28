"""
Video processing service using ffmpeg for concatenation without re-encoding.
"""
import subprocess
from pathlib import Path
from typing import List
import config
from utils.logger import setup_logger

logger = setup_logger("VideoProcessor")

class VideoProcessor:
    """Handles video processing operations using ffmpeg."""

    def __init__(self):
        """Initialize the video processor."""
        self.temp_dir = config.TEMP_DIR
        self.intro_path = config.INTRO_VIDEO_PATH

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
            logger.info(f"ffmpeg version: {result.stdout.split()[2]}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("ffmpeg is not installed or not in PATH")
            return False

    def create_concat_file(self, video_files: List[Path], concat_file_path: Path) -> None:
        """
        Create a concat demuxer file for ffmpeg.

        Args:
            video_files: List of video file paths to concatenate
            concat_file_path: Path where the concat file will be created
        """
        with open(concat_file_path, "w", encoding="utf-8") as f:
            for video_file in video_files:
                # Escape single quotes in file paths for ffmpeg
                escaped_path = str(video_file.absolute()).replace("'", "'\\''")
                f.write(f"file '{escaped_path}'\n")

        logger.debug(f"Created concat file: {concat_file_path}")

    def concatenate_videos(
        self,
        video_files: List[Path],
        output_filename: str = "final.mp4"
    ) -> Path:
        """
        Concatenate multiple videos without re-encoding.

        This method uses ffmpeg's concat demuxer with -c copy to merge videos
        without re-encoding, which is extremely fast and preserves quality.

        Args:
            video_files: List of video file paths to concatenate (in order)
            output_filename: Output filename

        Returns:
            Path to the concatenated video file

        Raises:
            RuntimeError: If concatenation fails
            ValueError: If video files list is empty
        """
        if not video_files:
            raise ValueError("No video files provided for concatenation")

        # Verify all input files exist
        for video_file in video_files:
            if not video_file.exists():
                raise FileNotFoundError(f"Input video not found: {video_file}")

        output_path = self.temp_dir / output_filename
        concat_file = self.temp_dir / f"concat_{output_filename}.txt"

        try:
            # Create concat file
            self.create_concat_file(video_files, concat_file)

            logger.info(f"Concatenating {len(video_files)} videos without re-encoding")

            # ffmpeg command with concat demuxer and stream copy (no re-encoding)
            cmd = [
                "ffmpeg",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-c", "copy",  # Stream copy - no re-encoding
                "-y",  # Overwrite output file if exists
                str(output_path)
            ]

            logger.debug(f"Running command: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True
            )

            if not output_path.exists():
                raise RuntimeError("Concatenation completed but output file not found")

            file_size = output_path.stat().st_size / 1024 / 1024  # MB
            logger.info(f"Successfully concatenated videos: {output_path.name} ({file_size:.2f} MB)")

            # Clean up concat file
            concat_file.unlink()

            return output_path

        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg failed: {e.stderr}")
            raise RuntimeError(f"Failed to concatenate videos: {e.stderr}")
        except Exception as e:
            logger.error(f"Unexpected error during concatenation: {e}")
            raise
        finally:
            # Clean up concat file if it exists
            if concat_file.exists():
                concat_file.unlink()

    def add_intro_to_clip(self, clip_path: Path, output_filename: str = None) -> Path:
        """
        Add the intro video to a clip without re-encoding.

        Args:
            clip_path: Path to the clip file
            output_filename: Custom output filename (optional)

        Returns:
            Path to the final video with intro
        """
        if not self.intro_path.exists():
            raise FileNotFoundError(f"Intro video not found: {self.intro_path}")

        if output_filename is None:
            output_filename = f"final_{clip_path.stem}.mp4"

        # Concatenate intro + clip
        return self.concatenate_videos(
            [self.intro_path, clip_path],
            output_filename
        )
