"""Simple JSON-based storage for photos metadata and settings."""

import json
import os
from pathlib import Path
import shutil
from typing import List, Any
from datetime import datetime
from dotenv import load_dotenv
from io import BytesIO
from data_models.models import *

load_dotenv()

# Resolve DATA_DIR relative to project root
PROJECT_ROOT = Path(
    __file__
).parent.parent.parent  # Go up from backend/core/ to project root
DATA_DIR = PROJECT_ROOT / os.getenv("DATA_DIR", "backend/data")
PHOTOS_DIR = DATA_DIR / "photos"
SETTINGS_FILE = DATA_DIR / "settings.json"
METADATA_FILE = DATA_DIR / "metadata.json"

# Ensure directories exist
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


def load_json(filepath: Path, default: Any) -> Any:
    """Load JSON file or return default if not exists."""
    if not filepath.exists():
        return default
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read().strip()
        if content == "":
            return default
        return json.loads(content)


def save_json(filepath: Path, data: Any) -> None:
    """Save data to JSON file."""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_settings() -> SettingsModel:
    """Get display settings."""
    return SettingsModel(**load_json(SETTINGS_FILE, {}))


def save_settings(settings: SettingsModel) -> None:
    """Save display settings."""
    settings.displayed_image = settings.displayed_image.rsplit(".", 1)[0]
    save_json(SETTINGS_FILE, settings.model_dump())


def get_metadata() -> MetadataModel:
    """Get photos metadata."""
    return MetadataModel(**load_json(METADATA_FILE, {"photos": []}))


def save_metadata(metadata: MetadataModel) -> None:
    """Save photos metadata."""
    save_json(METADATA_FILE, metadata.model_dump())


def add_photo(file: BytesIO, gallery_name: str, style: str, filename: str) -> None:
    """Add photo to gallery and metadata."""
    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery not found")

    style_path = gallery_path / style
    style_path.mkdir(parents=True, exist_ok=True)

    file_path = style_path / filename
    with open(file_path, "wb") as buffer:
        buffer.write(file.read())

    metadata = get_metadata()
    metadata.photos.append(
        PhotoMetadataModel(
            filename=filename,
            gallery=gallery_name,
            style=style,
            uploaded=datetime.now().isoformat(),
        )
    )
    save_metadata(metadata)


def delete_photo(filename: str, gallery_name: str) -> None:
    """Remove photo from gallery and metadata.

    Deletes every file in the gallery whose stem matches the photo's stem,
    across all style subdirectories and regardless of file extension
    (e.g., .jpg, .bin, etc.).
    """
    metadata = get_metadata()
    if not any(
        p.filename == filename and p.gallery == gallery_name for p in metadata.photos
    ):
        raise FileNotFoundError("Photo not found in metadata")

    stem = Path(filename).stem
    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery directory not found")

    # Walk the entire gallery directory and delete any file whose stem matches
    for file in gallery_path.rglob("*"):
        if file.is_file() and file.stem == stem:
            file.unlink()

    # Remove all metadata entries for this photo across every style
    metadata.photos = [
        p
        for p in metadata.photos
        if not (p.filename.rsplit(".", 1)[0] == filename.rsplit(".", 1)[0] and p.gallery == gallery_name)
    ]
    save_metadata(metadata)


def get_photo_path(gallery_name: str, style: str, filename: str) -> Path:
    """Get full path to a photo."""
    return PHOTOS_DIR / gallery_name / style / filename


def list_photos_in_gallery(
    gallery_name: str, style: str = "original"
) -> List[PhotoMetadataModel]:
    """List all photos with metadata for a specific gallery and style."""
    style = style if style != "" else "original"

    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery not found")

    metadata = get_metadata()
    photos_in_gallery = [
        p for p in metadata.photos if p.gallery == gallery_name and p.style == style
    ]

    def _sort_key(photo: PhotoMetadataModel) -> int:
        try:
            return int(Path(photo.filename).stem.rsplit("_", 1)[-1])
        except (ValueError, IndexError):
            return -1

    return sorted(photos_in_gallery, key=_sort_key)


def get_all_galleries() -> List[str]:
    """Get list of all galleries."""
    if not PHOTOS_DIR.exists():
        raise FileNotFoundError("Photos directory not found")
    galleries = [entry.name for entry in PHOTOS_DIR.iterdir() if entry.is_dir()]
    galleries.sort()
    return galleries


def create_gallery(gallery_name: str) -> None:
    """Create a new gallery."""
    gallery_path = PHOTOS_DIR / gallery_name
    if gallery_path.exists():
        raise FileExistsError("Gallery already exists")
    gallery_path.mkdir()


def delete_gallery(gallery_name: str) -> None:
    """Delete a gallery and its contents."""
    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    
    metadata = get_metadata()
    metadata.photos = [p for p in metadata.photos if p.gallery != gallery_name]
    save_metadata(metadata)
    
    shutil.rmtree(gallery_path)


def rename_gallery(old_name: str, new_name: str) -> None:
    """Rename a gallery."""
    old_path = PHOTOS_DIR / old_name
    new_path = PHOTOS_DIR / new_name
    if not old_path.exists() or not old_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    if new_path.exists():
        raise FileExistsError("New gallery name already exists")
    old_path.rename(new_path)
