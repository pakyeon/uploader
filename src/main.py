"""Main pipeline for Auto-Shorts-Pipeline.

Entry point for the video upload automation from Google Drive to YouTube Shorts.
"""

import argparse
import sys
from typing import Literal

from .config import Config
from .drive_module import DriveModule
from .youtube_module import YouTubeModule, QuotaExceededError
from .log_manager import logger


def run_pipeline(
    mode: Literal["fifo", "lifo"] = "fifo",
    filename: str | None = None,
) -> dict:
    """Execute the upload pipeline.

    Args:
        mode: File selection mode - 'fifo' (oldest) or 'lifo' (newest).
        filename: Specific filename to upload (manual mode).

    Returns:
        Pipeline execution result.
    """
    logger.info("=" * 60)
    logger.info("Starting Auto-Shorts-Pipeline")
    logger.info("=" * 60)

    result = {
        "success": False,
        "filename": None,
        "youtube": None,
        "error": None,
    }

    drive = None
    selected_file = None

    try:
        # Step 1: Initialize Drive module & authenticate
        logger.info("[Step 1] Initializing Google Drive...")
        drive = DriveModule()

        # Step 2: Select file
        logger.info(f"[Step 2] Selecting file (mode: {mode})...")
        selected_file = drive.select_file(mode=mode, filename=filename)

        if not selected_file:
            logger.warning("No files to upload. Pipeline completed.")
            result["error"] = "No files found"
            return result

        result["filename"] = selected_file["name"]
        logger.info(f"Selected: {selected_file['name']}")

        # Step 3: Parse metadata
        logger.info("[Step 3] Parsing file metadata...")
        metadata = drive.parse_filename(selected_file["name"])
        logger.info(f"Parsed title: {metadata['title']}")

        # Step 4: Download file
        logger.info("[Step 4] Downloading video from Drive...")
        video_stream = drive.download_file(selected_file["id"])

        # Step 5: Upload to YouTube
        logger.info("[Step 5] Uploading to YouTube Shorts...")
        youtube = YouTubeModule(drive.get_credentials())

        yt_result = youtube.upload_video(
            video_stream=video_stream,
            title=metadata["title"],
            date=metadata.get("date"),
        )
        result["youtube"] = yt_result

        # Step 6: Move to Archive
        logger.info("[Step 6] Moving file to Archive...")
        drive.move_file(selected_file["id"], "archive")

        result["success"] = True
        logger.info("=" * 60)
        logger.info("[SUCCESS] Pipeline completed successfully!")
        logger.info(f"Video URL: {yt_result.get('url')}")
        logger.info("=" * 60)

    except QuotaExceededError:
        logger.error("Pipeline stopped: YouTube quota exceeded")
        result["error"] = "YouTube quota exceeded"

        # Move to error folder if file was selected
        if drive and selected_file:
            drive.move_file(selected_file["id"], "error")

    except FileNotFoundError as e:
        logger.error(f"Configuration error: {e}")
        result["error"] = str(e)

    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        result["error"] = str(e)

        # Move to error folder if file was selected
        if drive and selected_file:
            try:
                drive.move_file(selected_file["id"], "error")
            except Exception:
                logger.warning("Could not move file to error folder")

    return result


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Auto-Shorts-Pipeline: Upload videos from Google Drive to YouTube Shorts",
    )
    parser.add_argument(
        "--mode",
        choices=["fifo", "lifo"],
        default="fifo",
        help="File selection mode: fifo (oldest first) or lifo (newest first)",
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="Specific filename to upload (manual mode)",
    )

    args = parser.parse_args()

    # Validate configuration
    if not Config.DRIVE_FOLDER_INPUT_ID:
        logger.error("DRIVE_FOLDER_INPUT_ID is not configured. Please set it in .env")
        sys.exit(1)

    result = run_pipeline(mode=args.mode, filename=args.file)

    if result["success"]:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
