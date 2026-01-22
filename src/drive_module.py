"""Google Drive module for Auto-Shorts-Pipeline.

Handles file detection, selection, and management in Google Drive.
"""

import io
import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build, Resource
from googleapiclient.http import MediaIoBaseDownload

from .config import Config
from .log_manager import logger

# OAuth scopes
SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.upload",
]


class DriveModule:
    """Google Drive operations for video file management."""

    def __init__(self):
        """Initialize DriveModule with authentication."""
        self.creds: Credentials | None = None
        self.service: Resource | None = None
        self._authenticate()

    def _authenticate(self) -> None:
        """Authenticate with Google Drive API using OAuth 2.0."""
        token_path = Config.TOKEN_PATH
        creds_path = Config.CREDENTIALS_PATH

        # Load existing token
        if token_path.exists():
            self.creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

        # Refresh or get new token
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                logger.info("Refreshing expired token...")
                self.creds.refresh(Request())
            else:
                if not creds_path.exists():
                    raise FileNotFoundError(
                        f"Credentials file not found: {creds_path}. "
                        "Please download it from Google Cloud Console."
                    )
                logger.info("Starting OAuth flow...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(creds_path), SCOPES
                )
                self.creds = flow.run_local_server(port=0)

            # Save token for future use
            with open(token_path, "w") as token:
                token.write(self.creds.to_json())
            logger.info(f"Token saved to {token_path}")

        self.service = build("drive", "v3", credentials=self.creds)
        logger.info("Google Drive API authenticated successfully")

    def list_files(self, folder_id: str | None = None) -> list[dict]:
        """List video files in the specified folder.

        Args:
            folder_id: Google Drive folder ID. Defaults to INPUT_FOLDER.

        Returns:
            List of file metadata dictionaries.
        """
        folder_id = folder_id or Config.DRIVE_FOLDER_INPUT_ID

        if not folder_id:
            raise ValueError("DRIVE_FOLDER_INPUT_ID is not configured in .env")

        # Build query for supported video formats
        formats = Config.get_supported_formats()
        mime_queries = [f"mimeType='video/{fmt}'" for fmt in formats]
        mime_query = " or ".join(mime_queries)

        query = f"'{folder_id}' in parents and ({mime_query}) and trashed=false"

        results = (
            self.service.files()
            .list(
                q=query,
                fields="files(id, name, createdTime, size)",
                orderBy="createdTime",
            )
            .execute()
        )

        files = results.get("files", [])
        logger.info(f"Found {len(files)} video file(s) in Input folder")
        return files

    def select_file(
        self,
        mode: Literal["fifo", "lifo"] = "fifo",
        filename: str | None = None,
    ) -> dict | None:
        """Select a file to upload based on mode.

        Args:
            mode: Selection mode - 'fifo' (oldest first) or 'lifo' (newest first).
            filename: Specific filename to select (manual mode).

        Returns:
            Selected file metadata or None if no files available.
        """
        files = self.list_files()

        if not files:
            logger.warning("No video files found in Input folder")
            return None

        if filename:
            # Manual mode: find by filename
            for f in files:
                if f["name"] == filename:
                    logger.info(f"Selected file (manual): {f['name']}")
                    return f
            logger.warning(f"File not found: {filename}")
            return None

        # Auto mode
        if mode == "lifo":
            selected = files[-1]  # Most recent
        else:
            selected = files[0]  # Oldest (FIFO)

        logger.info(f"Selected file ({mode.upper()}): {selected['name']}")
        return selected

    def parse_filename(self, filename: str) -> dict:
        """Parse filename to extract metadata.

        Filename format: YYYYMMDD_Title1_Title2_숏폼.mp4

        Args:
            filename: Video filename.

        Returns:
            Dictionary with parsed metadata.
        """
        # Remove extension
        name = Path(filename).stem
        parts = name.split("_")

        # Extract date if present (8 digits at start)
        date_str = None
        title_parts = parts

        if parts and re.match(r"^\d{8}$", parts[0]):
            date_str = parts[0]
            title_parts = parts[1:]

        # Remove common suffixes like '숏폼', 'shorts', etc.
        suffixes_to_remove = ["숏폼", "shorts", "short", "릴스", "reels"]
        if title_parts and title_parts[-1].lower() in suffixes_to_remove:
            title_parts = title_parts[:-1]

        # Join remaining parts with space
        title = (
            " ".join(title_parts)
            if title_parts
            else f"Video_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        )

        # Format date for description
        formatted_date = None
        if date_str:
            try:
                dt = datetime.strptime(date_str, "%Y%m%d")
                formatted_date = dt.strftime("%Y.%m.%d")
            except ValueError:
                pass

        return {
            "title": title,
            "date": formatted_date,
            "original_filename": filename,
        }

    def download_file(self, file_id: str) -> io.BytesIO:
        """Download file content as bytes stream.

        Args:
            file_id: Google Drive file ID.

        Returns:
            BytesIO stream containing file content.
        """
        logger.info(f"Downloading file: {file_id}")
        request = self.service.files().get_media(fileId=file_id)

        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)

        done = False
        while not done:
            status, done = downloader.next_chunk()
            if status:
                logger.info(f"Download progress: {int(status.progress() * 100)}%")

        buffer.seek(0)
        logger.info("Download completed")
        return buffer

    def move_file(self, file_id: str, destination: Literal["archive", "error"]) -> bool:
        """Move file to Archive or Error folder.

        Args:
            file_id: Google Drive file ID.
            destination: Target folder - 'archive' or 'error'.

        Returns:
            True if successful, False otherwise.
        """
        dest_folder_id = (
            Config.DRIVE_FOLDER_ARCHIVE_ID
            if destination == "archive"
            else Config.DRIVE_FOLDER_ERROR_ID
        )

        if not dest_folder_id:
            logger.error(f"Destination folder ID not configured for: {destination}")
            return False

        try:
            # Get current parent
            file = self.service.files().get(fileId=file_id, fields="parents").execute()
            previous_parents = ",".join(file.get("parents", []))

            # Move to new folder
            self.service.files().update(
                fileId=file_id,
                addParents=dest_folder_id,
                removeParents=previous_parents,
                fields="id, parents",
            ).execute()

            logger.info(f"Moved file to {destination} folder")
            return True
        except Exception as e:
            logger.error(f"Failed to move file: {e}")
            return False

    def get_credentials(self) -> Credentials:
        """Get the authenticated credentials for use by other modules.

        Returns:
            Authenticated Google credentials.
        """
        if not self.creds:
            raise RuntimeError("Not authenticated. Call _authenticate() first.")
        return self.creds
