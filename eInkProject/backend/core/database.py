"""Simple JSON-based storage for photos metadata and settings."""
import json
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

# Use /app/data in Docker, ./data in local dev
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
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
