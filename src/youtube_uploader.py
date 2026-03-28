"""
YouTube uploader module for handling video uploads to YouTube.
"""

import os
import logging
import pickle
from pathlib import Path
from typing import Optional, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# YouTube API scopes
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']


class YouTubeUploader:
    """Handles authentication and uploading videos to YouTube."""

    def __init__(
        self,
        client_secrets_file: str,
        credentials_file: str,
        default_privacy: str = "private",
        default_category: str = "20",
        default_tags: Optional[List[str]] = None
    ):
        """
        Initialize the YouTube uploader.

        Args:
            client_secrets_file: Path to the OAuth2 client secrets JSON file
            credentials_file: Path where user credentials will be stored
            default_privacy: Default privacy status ("private", "public", or "unlisted")
            default_category: Default category ID (20 = Gaming)
            default_tags: Default list of tags
        """
        self.client_secrets_file = Path(client_secrets_file)
        self.credentials_file = Path(credentials_file)
        self.default_privacy = default_privacy
        self.default_category = default_category
        self.default_tags = default_tags or []
        self.youtube = None

    def authenticate(self) -> bool:
        """
        Authenticate with YouTube API using OAuth2.

        Returns:
            True if authentication successful, False otherwise
        """
        try:
            creds = None

            # Load existing credentials if they exist
            if self.credentials_file.exists():
                try:
                    with open(self.credentials_file, 'rb') as token:
                        creds = pickle.load(token)
                    logger.info("Loaded existing YouTube credentials")
                except Exception as e:
                    logger.warning(f"Could not load credentials: {e}")

            # If credentials don't exist or are invalid, request new ones
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    logger.info("Refreshing expired credentials")
                    creds.refresh(Request())
                else:
                    if not self.client_secrets_file.exists():
                        logger.error(f"Client secrets file not found: {self.client_secrets_file}")
                        return False

                    logger.info("Starting OAuth2 flow for new credentials")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.client_secrets_file),
                        SCOPES
                    )
                    creds = flow.run_local_server(port=0)

                # Save credentials for future use
                with open(self.credentials_file, 'wb') as token:
                    pickle.dump(creds, token)
                logger.info(f"Saved credentials to {self.credentials_file}")

            # Build the YouTube API client
            self.youtube = build('youtube', 'v3', credentials=creds)
            logger.info("Successfully authenticated with YouTube API")
            return True

        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return False

    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str = "",
        privacy: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Optional[str]:
        """
        Upload a video to YouTube.

        Args:
            video_path: Path to the video file
            title: Video title
            description: Video description
            privacy: Privacy status (uses default if None)
            category: Category ID (uses default if None)
            tags: List of tags (uses default if None)

        Returns:
            YouTube video URL if successful, None otherwise
        """
        if not self.youtube:
            logger.error("Not authenticated. Call authenticate() first.")
            return None

        video_path = Path(video_path)
        if not video_path.exists():
            logger.error(f"Video file not found: {video_path}")
            return None

        try:
            privacy = privacy or self.default_privacy
            category = category or self.default_category
            tags = tags or self.default_tags

            logger.info(f"Uploading video: {video_path.name}")
            logger.info(f"Title: {title}")
            logger.info(f"Privacy: {privacy}")

            # Prepare video metadata
            body = {
                'snippet': {
                    'title': title,
                    'description': description,
                    'tags': tags,
                    'categoryId': category
                },
                'status': {
                    'privacyStatus': privacy,
                    'selfDeclaredMadeForKids': False
                }
            }

            # Create MediaFileUpload object
            media = MediaFileUpload(
                str(video_path),
                mimetype='video/mp4',
                resumable=True,
                chunksize=1024 * 1024  # 1MB chunks
            )

            # Execute upload request
            request = self.youtube.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"Upload progress: {progress}%")

            video_id = response['id']
            video_url = f"https://www.youtube.com/watch?v={video_id}"

            logger.info(f"Upload completed successfully!")
            logger.info(f"Video ID: {video_id}")
            logger.info(f"Video URL: {video_url}")

            return video_url

        except HttpError as e:
            logger.error(f"HTTP error during upload: {e}")
            return None
        except Exception as e:
            logger.error(f"Error uploading video: {e}")
            return None

    def verify_authentication(self) -> bool:
        """
        Verify that authentication is working.

        Returns:
            True if authenticated and can access API, False otherwise
        """
        if not self.youtube:
            return False

        try:
            # Try to list channels (simple API call to verify access)
            request = self.youtube.channels().list(
                part='snippet',
                mine=True
            )
            response = request.execute()

            if 'items' in response and len(response['items']) > 0:
                channel_title = response['items'][0]['snippet']['title']
                logger.info(f"Authenticated as: {channel_title}")
                return True

            return False

        except Exception as e:
            logger.error(f"Authentication verification failed: {e}")
            return False
