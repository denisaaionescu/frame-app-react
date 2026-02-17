"""Simple JSON-based storage for photos metadata and settings."""
import json
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Use /app/data in Docker, ./data in local dev
DATA_DIR = Path(os.getenv("DATA_DIR", "/"))
PHOTOS_DIR = DATA_DIR / "photos"
SETTINGS_FILE = DATA_DIR / "settings.json"
METADATA_FILE = DATA_DIR / "metadata.json"

# Ensure directories exist
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


def load_json(filepath: Path, default: Any) -> Any:
    """Load JSON file or return default if not exists."""
    if not filepath.exists():
        return default
    with open(filepath, 'r') as f:
        return json.load(f)


def save_json(filepath: Path, data: Any) -> None:
    """Save data to JSON file."""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)


def get_settings() -> Dict[str, Any]:
    """Get display settings."""
    return load_json(SETTINGS_FILE, {
        "rotation_interval": 300,  # seconds
        "shuffle": False,
        "current_photo_index": 0,
        "auto_rotate": True
    })


def save_settings(settings: Dict[str, Any]) -> None:
    """Save display settings."""
    save_json(SETTINGS_FILE, settings)


def get_metadata() -> Dict[str, List[Dict]]:
    """Get photos metadata."""
    return load_json(METADATA_FILE, {"photos": []})


def save_metadata(metadata: Dict[str, List[Dict]]) -> None:
    """Save photos metadata."""
    save_json(METADATA_FILE, metadata)


def add_photo(filename: str, favorite: bool = False) -> None:
    """Add photo to metadata."""
    metadata = get_metadata()
    metadata["photos"].append({
        "filename": filename,
        "uploaded": datetime.now().isoformat(),
        "favorite": favorite
    })
    save_metadata(metadata)


def remove_photo(filename: str) -> None:
    """Remove photo from metadata."""
    metadata = get_metadata()
    metadata["photos"] = [p for p in metadata["photos"] if p["filename"] != filename]
    save_metadata(metadata)


def get_photo_path(filename: str) -> Path:
    """Get full path to a photo."""
    return PHOTOS_DIR / filename


def list_photos() -> List[Dict[str, Any]]:
    """List all photos with metadata."""
    return get_metadata()["photos"]


def get_all_galleries() -> List[str]:
    """Get list of all galleries."""
    if not PHOTOS_DIR.exists():
        raise FileNotFoundError("Photos directory not found")
    return [entry.name for entry in PHOTOS_DIR.iterdir() if entry.is_dir()]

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
    for item in gallery_path.iterdir():
        if item.is_file():
            item.unlink()
        elif item.is_dir():
            delete_gallery(item.name)  # Recursive delete for subdirectories
    gallery_path.rmdir()

def rename_gallery(old_name: str, new_name: str) -> None:
    """Rename a gallery."""
    old_path = PHOTOS_DIR / old_name
    new_path = PHOTOS_DIR / new_name
    if not old_path.exists() or not old_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    if new_path.exists():
        raise FileExistsError("New gallery name already exists")
    old_path.rename(new_path)