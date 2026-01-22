"""Create and upload a test video to Google Drive."""

import os
from datetime import datetime
from googleapiclient.http import MediaFileUpload
from moviepy import ColorClip, TextClip, CompositeVideoClip

from src.config import Config
from src.drive_module import DriveModule
from src.log_manager import logger


def create_test_video(filename: str, duration: int = 5):
    """Create a simple test video using moviepy."""
    logger.info(f"Creating test video: {filename}")

    # Create a red background (vertical for Shorts: 1080x1920)
    # Using smaller size for faster test: 540x960
    clip = ColorClip(size=(540, 960), color=(255, 0, 0), duration=duration)

    # Add text (requires ImageMagick, skipping text if complex)
    # Just simple color clip for now to avoid ImageMagick dependency issues

    clip.write_videofile(filename, fps=24, codec="libx264", audio=False, logger=None)
    logger.info("Test video created locally")


def upload_to_drive(local_path: str, remote_name: str):
    """Upload file to Drive Input folder."""
    logger.info("Uploading to Google Drive...")

    drive = DriveModule()  # Will use existing token

    file_metadata = {"name": remote_name, "parents": [Config.DRIVE_FOLDER_INPUT_ID]}

    media = MediaFileUpload(local_path, mimetype="video/mp4", resumable=True)

    file = (
        drive.service.files()
        .create(body=file_metadata, media_body=media, fields="id")
        .execute()
    )

    logger.info(f"Uploaded to Drive. File ID: {file.get('id')}")


def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"test_video_{timestamp}.mp4"
    # Format: YYYYMMDD_Title_Shorts.mp4
    remote_name = (
        f"{datetime.now().strftime('%Y%m%d')}_TestUpload_{timestamp}_Shorts.mp4"
    )

    try:
        create_test_video(filename)
        upload_to_drive(filename, remote_name)
    finally:
        if os.path.exists(filename):
            os.remove(filename)
            logger.info("Cleaned up local file")


if __name__ == "__main__":
    main()
