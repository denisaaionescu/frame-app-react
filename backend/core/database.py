"""Simple JSON-based storage for photos metadata and settings."""
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Union, BinaryIO, Optional
from datetime import datetime
from dotenv import load_dotenv
from fastapi import UploadFile
from io import BytesIO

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


async def add_photo(file: Union[UploadFile, BytesIO], gallery_name: str, style: str, filename: Optional[str] = None) -> None:
    """Add photo to gallery and metadata."""
    # Handle filename
    if filename is None:
        if isinstance(file, UploadFile):
            filename = file.filename
        else:
            raise ValueError("Filename must be provided for BytesIO objects")
    
    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    
    # Save uploaded file to the gallery's specific style directory
    style_path = gallery_path / style
    style_path.mkdir(parents=True, exist_ok=True)
    
    if filename is None:
        raise ValueError("Invalid filename")
    
    file_path = style_path / filename
    with open(file_path, "wb") as buffer:
        # Handle both UploadFile and BytesIO
        if isinstance(file, UploadFile):
            content = await file.read()  # Use async read for UploadFile
        else:
            content = file.read()  # Synchronous read for BytesIO
        buffer.write(content)

    
    metadata = get_metadata()
    metadata["photos"].append({
        "filename": filename,
        "gallery": gallery_name,
        "style": style,
        "uploaded": datetime.now().isoformat()
    })
    save_metadata(metadata)


def remove_photo(filename: str) -> None:
    """Remove photo from metadata."""
    metadata = get_metadata()
    metadata["photos"] = [p for p in metadata["photos"] if p["filename"] != filename]
    save_metadata(metadata)


def get_photo_path(gallery_name: str, style: str, filename: str) -> Path:
    """Get full path to a photo."""
    return PHOTOS_DIR / gallery_name / style / filename


def list_photos_in_gallery(gallery_name: str) -> List[Dict[str, Any]]:
    """List all photos with metadata for a specific gallery."""
    gallery_path = PHOTOS_DIR / gallery_name
    if not gallery_path.exists() or not gallery_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    
    photos = get_metadata()["photos"]
    photos_in_gallery = [p for p in photos if p["gallery"] == gallery_name]
    
    return photos_in_gallery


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