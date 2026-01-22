"""YouTube module for Auto-Shorts-Pipeline.

Handles YouTube Shorts video uploads using YouTube Data API v3.
"""

import io
from datetime import datetime

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build, Resource
from googleapiclient.http import MediaIoBaseUpload
from googleapiclient.errors import HttpError

from .config import Config
from .log_manager import logger


class QuotaExceededError(Exception):
    """Raised when YouTube API quota is exceeded."""

    pass


class YouTubeModule:
    """YouTube Shorts upload operations."""

    def __init__(self, credentials: Credentials):
        """Initialize YouTubeModule with credentials.

        Args:
            credentials: Authenticated Google OAuth credentials.
        """
        self.service: Resource = build("youtube", "v3", credentials=credentials)
        logger.info("YouTube API initialized successfully")

    def build_metadata(
        self,
        title: str,
        date: str | None = None,
        description: str | None = None,
    ) -> dict:
        """Build video metadata optimized for Shorts.

        Args:
            title: Video title.
            date: Optional date string for description.
            description: Optional custom description.

        Returns:
            Metadata dictionary for YouTube API.
        """
        # Ensure #Shorts is in title for proper categorization
        if "#Shorts" not in title and "#shorts" not in title:
            full_title = f"{title} #Shorts"
        else:
            full_title = title

        # Build description
        if description:
            full_description = description
        else:
            date_part = f"[{date}] " if date else ""
            full_description = f"#Shorts {date_part}[Auto Upload]"

        tags = Config.get_youtube_tags()

        metadata = {
            "snippet": {
                "title": full_title,
                "description": full_description,
                "tags": tags,
                "categoryId": "22",  # People & Blogs (good for Shorts)
            },
            "status": {
                "privacyStatus": Config.YOUTUBE_VISIBILITY,
                "selfDeclaredMadeForKids": False,
            },
        }

        logger.info(
            f"Built metadata: title='{full_title}', visibility={Config.YOUTUBE_VISIBILITY}"
        )
        return metadata

    def upload_video(
        self,
        video_stream: io.BytesIO,
        title: str,
        date: str | None = None,
        description: str | None = None,
    ) -> dict:
        """Upload a video to YouTube as Shorts.

        Args:
            video_stream: BytesIO stream containing video data.
            title: Video title.
            date: Optional date string for description.
            description: Optional custom description.

        Returns:
            YouTube API response with video details.

        Raises:
            QuotaExceededError: If YouTube API quota is exceeded.
            HttpError: For other API errors.
        """
        metadata = self.build_metadata(title, date, description)

        # Set up resumable upload
        media = MediaIoBaseUpload(
            video_stream,
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024,  # 1MB chunks
        )

        request = self.service.videos().insert(
            part="snippet,status",
            body=metadata,
            media_body=media,
        )

        logger.info("Starting YouTube upload...")

        try:
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"Upload progress: {progress}%")

            video_id = response.get("id")
            video_url = f"https://www.youtube.com/shorts/{video_id}"

            logger.info(f"[SUCCESS] YouTube upload completed: {video_url}")

            return {
                "success": True,
                "video_id": video_id,
                "url": video_url,
                "title": response.get("snippet", {}).get("title"),
            }

        except HttpError as e:
            error_content = e.content.decode("utf-8") if e.content else str(e)

            # Check for quota exceeded
            if e.resp.status == 403 and "quotaExceeded" in error_content:
                logger.error("[ERROR] YouTube Quota exceeded. Daily limit reached.")
                raise QuotaExceededError("YouTube API daily quota exceeded")

            logger.error(f"[ERROR] YouTube upload failed: {error_content}")
            raise

    def check_quota_error(self, error: HttpError) -> bool:
        """Check if error is quota related.

        Args:
            error: HttpError from API call.

        Returns:
            True if quota exceeded, False otherwise.
        """
        if error.resp.status != 403:
            return False

        error_content = error.content.decode("utf-8") if error.content else ""
        return "quotaExceeded" in error_content
