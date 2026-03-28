"""
YouTube upload service using Google API.
"""
import os
from pathlib import Path
from typing import Optional
import http.client
import httplib2
import random
import time

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

import config
from utils.logger import setup_logger

logger = setup_logger("YouTubeUploader")

# OAuth 2.0 scope for uploading videos
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

# Retry configuration
MAX_RETRIES = 10
RETRIABLE_EXCEPTIONS = (
    httplib2.HttpLib2Error,
    IOError,
    http.client.NotConnected,
    http.client.IncompleteRead,
    http.client.ImproperConnectionState,
    http.client.CannotSendRequest,
    http.client.CannotSendHeader,
    http.client.ResponseNotReady,
    http.client.BadStatusLine,
)
RETRIABLE_STATUS_CODES = [500, 502, 503, 504]

class YouTubeUploader:
    """Handles uploading videos to YouTube."""

    def __init__(self):
        """Initialize the YouTube uploader."""
        self.credentials = None
        self.youtube = None
        self.authenticate()

    def authenticate(self) -> None:
        """
        Authenticate with YouTube API using OAuth 2.0.

        This method handles both initial authentication and token refresh.
        """
        token_path = Path("token.json")

        # Load existing credentials
        if token_path.exists():
            self.credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)

        # Refresh or create new credentials
        if not self.credentials or not self.credentials.valid:
            if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                logger.info("Refreshing expired credentials")
                self.credentials.refresh(Request())
            else:
                logger.info("Starting OAuth 2.0 flow for new credentials")
                flow = InstalledAppFlow.from_client_secrets_file(
                    config.YOUTUBE_CLIENT_SECRETS,
                    SCOPES
                )
                self.credentials = flow.run_local_server(port=0)

            # Save credentials for future use
            with open(token_path, "w") as token:
                token.write(self.credentials.to_json())
            logger.info("Credentials saved to token.json")

        # Build YouTube API client
        self.youtube = build("youtube", "v3", credentials=self.credentials)
        logger.info("Successfully authenticated with YouTube API")

    def upload_video(
        self,
        video_path: Path,
        title: str,
        description: str = "",
        category: str = None,
        privacy_status: str = None,
        tags: Optional[list] = None
    ) -> str:
        """
        Upload a video to YouTube.

        Args:
            video_path: Path to the video file
            title: Video title
            description: Video description
            category: YouTube category ID (uses config default if None)
            privacy_status: Privacy status (public, private, unlisted)
            tags: List of video tags

        Returns:
            YouTube video URL

        Raises:
            FileNotFoundError: If video file doesn't exist
            RuntimeError: If upload fails
        """
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        if category is None:
            category = config.YOUTUBE_DEFAULT_CATEGORY

        if privacy_status is None:
            privacy_status = config.YOUTUBE_DEFAULT_PRIVACY

        if tags is None:
            tags = ["Twitch", "Clip", "Highlight"]

        logger.info(f"Uploading video to YouTube: {video_path.name}")
        logger.info(f"Title: {title}")
        logger.info(f"Privacy: {privacy_status}")

        # Prepare video metadata
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": category
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False
            }
        }

        # Create media upload object
        media = MediaFileUpload(
            str(video_path),
            chunksize=-1,  # Upload in a single request
            resumable=True,
            mimetype="video/*"
        )

        # Insert video
        insert_request = self.youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=media
        )

        video_id = self._resumable_upload(insert_request)
        video_url = f"https://www.youtube.com/watch?v={video_id}"

        logger.info(f"Successfully uploaded video: {video_url}")
        return video_url

    def _resumable_upload(self, request) -> str:
        """
        Execute a resumable upload with exponential backoff retry logic.

        Args:
            request: YouTube API insert request

        Returns:
            Video ID of the uploaded video

        Raises:
            RuntimeError: If upload fails after all retries
        """
        response = None
        error = None
        retry = 0

        while response is None:
            try:
                logger.info(f"Uploading file... (attempt {retry + 1})")
                status, response = request.next_chunk()

                if response is not None:
                    if "id" in response:
                        video_id = response["id"]
                        logger.info(f"Video ID: {video_id}")
                        return video_id
                    else:
                        raise RuntimeError(f"Upload failed with unexpected response: {response}")

                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"Upload progress: {progress}%")

            except HttpError as e:
                if e.resp.status in RETRIABLE_STATUS_CODES:
                    error = f"HTTP error {e.resp.status}: {e.content}"
                else:
                    raise RuntimeError(f"HTTP error during upload: {e}")

            except RETRIABLE_EXCEPTIONS as e:
                error = f"Retriable error: {e}"

            if error is not None:
                logger.warning(error)
                retry += 1

                if retry > MAX_RETRIES:
                    raise RuntimeError(f"Upload failed after {MAX_RETRIES} retries")

                # Exponential backoff
                sleep_seconds = random.random() * (2 ** retry)
                logger.info(f"Retrying in {sleep_seconds:.2f} seconds...")
                time.sleep(sleep_seconds)

    def get_video_info(self, video_id: str) -> dict:
        """
        Get information about a YouTube video.

        Args:
            video_id: YouTube video ID

        Returns:
            Dictionary with video information
        """
        request = self.youtube.videos().list(
            part="snippet,status,statistics",
            id=video_id
        )
        response = request.execute()

        if "items" in response and len(response["items"]) > 0:
            return response["items"][0]

        return {}
