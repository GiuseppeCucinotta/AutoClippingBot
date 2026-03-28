"""
Cleanup utility to manage disk space by removing old temporary files.
"""
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import List
import config
from utils.logger import setup_logger

logger = setup_logger("Cleanup")

def get_old_files(directory: Path, max_age_hours: int) -> List[Path]:
    """
    Get files older than the specified age.

    Args:
        directory: Directory to scan
        max_age_hours: Maximum age in hours

    Returns:
        List of Path objects for old files
    """
    if not directory.exists():
        return []

    cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
    old_files = []

    for file_path in directory.iterdir():
        if file_path.is_file() and file_path.name != ".gitkeep":
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_mtime < cutoff_time:
                old_files.append(file_path)

    return old_files

def cleanup_temp_files(max_age_hours: int = None) -> int:
    """
    Remove temporary files older than the specified age.

    Args:
        max_age_hours: Maximum age in hours (uses config default if None)

    Returns:
        Number of files deleted
    """
    if max_age_hours is None:
        max_age_hours = config.CLEANUP_MAX_AGE

    logger.info(f"Starting cleanup of files older than {max_age_hours} hours")

    old_files = get_old_files(config.TEMP_DIR, max_age_hours)
    deleted_count = 0
    freed_space = 0

    for file_path in old_files:
        try:
            file_size = file_path.stat().st_size
            file_path.unlink()
            deleted_count += 1
            freed_space += file_size
            logger.info(f"Deleted: {file_path.name} ({file_size / 1024 / 1024:.2f} MB)")
        except Exception as e:
            logger.error(f"Failed to delete {file_path}: {e}")

    if deleted_count > 0:
        logger.info(
            f"Cleanup complete: {deleted_count} files deleted, "
            f"{freed_space / 1024 / 1024:.2f} MB freed"
        )
    else:
        logger.info("No old files to clean up")

    return deleted_count

def cleanup_old_logs(max_age_days: int = 30) -> int:
    """
    Remove log files older than the specified age.

    Args:
        max_age_days: Maximum age in days

    Returns:
        Number of log files deleted
    """
    logger.info(f"Starting cleanup of logs older than {max_age_days} days")

    old_logs = get_old_files(config.LOGS_DIR, max_age_days * 24)
    deleted_count = 0

    for log_file in old_logs:
        try:
            log_file.unlink()
            deleted_count += 1
            logger.info(f"Deleted old log: {log_file.name}")
        except Exception as e:
            logger.error(f"Failed to delete log {log_file}: {e}")

    return deleted_count

def periodic_cleanup():
    """Run periodic cleanup in a loop."""
    logger.info(f"Starting periodic cleanup (interval: {config.CLEANUP_INTERVAL} hours)")

    while True:
        try:
            cleanup_temp_files()
            cleanup_old_logs()
        except Exception as e:
            logger.error(f"Error during periodic cleanup: {e}")

        # Sleep for the configured interval
        time.sleep(config.CLEANUP_INTERVAL * 3600)
