from pydantic import BaseModel


class SettingsModel(BaseModel):
    """Settings model for frame worker."""
    timer_seconds: int = 1800  # Default to 30 minutes
    displayed_gallery: str = ""
    displayed_style: str = ""
    displayed_image: str = ""
    display_continuous_image: bool = False


class PhotoMetadataModel(BaseModel):
    """Photo metadata model."""
    filename: str
    gallery: str
    style: str
    uploaded: str  # ISO format datetime string


class MetadataModel(BaseModel):
    """Metadata model for photos."""
    photos: list[PhotoMetadataModel] = []