"""
Utility functions for file management, cleanup, and helpers.
"""

import os
import logging
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Optional
import psutil

logger = logging.getLogger(__name__)


def cleanup_old_files(directory: str, max_age_days: int) -> int:
    """
    Delete files older than specified number of days.

    Args:
        directory: Directory to clean up
        max_age_days: Maximum age of files in days

    Returns:
        Number of files deleted
    """
    try:
        directory = Path(directory)
        if not directory.exists():
            logger.warning(f"Directory does not exist: {directory}")
            return 0

        cutoff_time = time.time() - (max_age_days * 86400)  # 86400 seconds in a day
        deleted_count = 0
        freed_space = 0

        logger.info(f"Cleaning up files older than {max_age_days} days in {directory}")

        for file_path in directory.iterdir():
            if file_path.is_file():
                try:
                    file_mtime = file_path.stat().st_mtime

                    if file_mtime < cutoff_time:
                        file_size = file_path.stat().st_size
                        file_path.unlink()
                        deleted_count += 1
                        freed_space += file_size
                        logger.debug(f"Deleted old file: {file_path.name}")

                except Exception as e:
                    logger.error(f"Error deleting file {file_path}: {e}")

        freed_mb = freed_space / 1024 / 1024
        logger.info(f"Cleanup completed: {deleted_count} files deleted, {freed_mb:.2f} MB freed")
        return deleted_count

    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        return 0


def get_disk_usage(path: str) -> dict:
    """
    Get disk usage statistics for a given path.

    Args:
        path: Path to check disk usage for

    Returns:
        Dictionary with disk usage stats (total, used, free, percent)
    """
    try:
        usage = psutil.disk_usage(path)
        return {
            'total': usage.total,
            'used': usage.used,
            'free': usage.free,
            'percent': usage.percent,
            'total_gb': usage.total / (1024 ** 3),
            'used_gb': usage.used / (1024 ** 3),
            'free_gb': usage.free / (1024 ** 3)
        }
    except Exception as e:
        logger.error(f"Error getting disk usage: {e}")
        return {}


def format_file_size(bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        bytes: File size in bytes

    Returns:
        Formatted string (e.g., "1.23 GB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes < 1024.0:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024.0
    return f"{bytes:.2f} PB"


def sanitize_filename(filename: str, max_length: int = 200) -> str:
    """
    Sanitize filename to remove invalid characters.

    Args:
        filename: Original filename
        max_length: Maximum length of filename

    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '')

    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')

    # Truncate if too long
    if len(filename) > max_length:
        filename = filename[:max_length]

    # Replace multiple spaces with single space
    filename = ' '.join(filename.split())

    return filename


def generate_unique_filename(base_name: str, directory: str, extension: str = "") -> str:
    """
    Generate a unique filename by adding a counter if file exists.

    Args:
        base_name: Base name for the file
        directory: Directory where file will be saved
        extension: File extension (with or without dot)

    Returns:
        Unique filename
    """
    directory = Path(directory)
    if not extension.startswith('.') and extension:
        extension = f".{extension}"

    base_name = sanitize_filename(base_name)
    filename = f"{base_name}{extension}"
    file_path = directory / filename

    counter = 1
    while file_path.exists():
        filename = f"{base_name}_{counter}{extension}"
        file_path = directory / filename
        counter += 1

    return filename


def get_directory_size(directory: str) -> int:
    """
    Calculate total size of all files in a directory.

    Args:
        directory: Directory path

    Returns:
        Total size in bytes
    """
    try:
        directory = Path(directory)
        if not directory.exists():
            return 0

        total_size = 0
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                total_size += file_path.stat().st_size

        return total_size

    except Exception as e:
        logger.error(f"Error calculating directory size: {e}")
        return 0


def list_old_files(directory: str, max_age_days: int) -> List[dict]:
    """
    List files older than specified number of days.

    Args:
        directory: Directory to check
        max_age_days: Maximum age of files in days

    Returns:
        List of dictionaries with file information
    """
    try:
        directory = Path(directory)
        if not directory.exists():
            return []

        cutoff_time = time.time() - (max_age_days * 86400)
        old_files = []

        for file_path in directory.iterdir():
            if file_path.is_file():
                try:
                    file_mtime = file_path.stat().st_mtime
                    if file_mtime < cutoff_time:
                        old_files.append({
                            'path': str(file_path),
                            'name': file_path.name,
                            'size': file_path.stat().st_size,
                            'modified': datetime.fromtimestamp(file_mtime),
                            'age_days': (time.time() - file_mtime) / 86400
                        })
                except Exception as e:
                    logger.error(f"Error reading file {file_path}: {e}")

        return old_files

    except Exception as e:
        logger.error(f"Error listing old files: {e}")
        return []


def create_timestamp() -> str:
    """
    Create a timestamp string for filenames.

    Returns:
        Timestamp string (YYYYMMDD_HHMMSS)
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")
