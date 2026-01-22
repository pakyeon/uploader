"""Configuration loader for Auto-Shorts-Pipeline."""

import os
from pathlib import Path
from typing import Literal

import yaml
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # Paths
    BASE_DIR = Path(__file__).parent.parent
    CREDENTIALS_PATH = Path(os.getenv("GOOGLE_CREDENTIALS_PATH", "./credentials.json"))
    TOKEN_PATH = BASE_DIR / "token.json"
    CONFIG_PATH = BASE_DIR / "config.yaml"
    LOG_FILE = Path(os.getenv("LOG_FILE", "./logs/execution.log"))

    # Google Drive Folder IDs
    DRIVE_FOLDER_INPUT_ID = os.getenv("DRIVE_FOLDER_INPUT_ID", "")
    DRIVE_FOLDER_ARCHIVE_ID = os.getenv("DRIVE_FOLDER_ARCHIVE_ID", "")
    DRIVE_FOLDER_ERROR_ID = os.getenv("DRIVE_FOLDER_ERROR_ID", "")

    # YouTube
    YOUTUBE_VISIBILITY: Literal["public", "unlisted", "private"] = os.getenv(
        "YOUTUBE_VISIBILITY", "public"
    )  # type: ignore

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Loaded from config.yaml
    _yaml_config: dict | None = None

    @classmethod
    def load_yaml(cls) -> dict:
        """Load YAML configuration file."""
        if cls._yaml_config is None:
            if cls.CONFIG_PATH.exists():
                with open(cls.CONFIG_PATH, "r", encoding="utf-8") as f:
                    cls._yaml_config = yaml.safe_load(f) or {}
            else:
                cls._yaml_config = {}
        return cls._yaml_config

    @classmethod
    def get_supported_formats(cls) -> list[str]:
        """Get supported video formats."""
        config = cls.load_yaml()
        return config.get("google_drive", {}).get(
            "supported_formats", ["mp4", "mov", "mkv"]
        )

    @classmethod
    def get_youtube_tags(cls) -> list[str]:
        """Get default YouTube tags."""
        config = cls.load_yaml()
        return config.get("youtube", {}).get("tags", ["shorts", "shortform"])

    @classmethod
    def get_max_duration(cls) -> int:
        """Get maximum video duration in seconds."""
        config = cls.load_yaml()
        return config.get("youtube", {}).get("max_duration_seconds", 60)
