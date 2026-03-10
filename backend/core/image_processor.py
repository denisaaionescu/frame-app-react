"""Dithering & Spectra 6 logic."""
import os
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
from PIL import Image, ImageEnhance, ImageOps
from io import BytesIO
import numpy as np
from . import database

# Saturation multiplier applied before palette quantization.
# 1.0 = no change, 1.5 = 50% more saturated, 2.0 = double saturation.
SATURATION_FACTOR = 1.5
CONTRAST_FACTOR = 1.2  # Optional contrast boost for better dithering results


def resize_to_display(
    image_bytes: bytes,
    target_width: int = 480,
    target_height: int = 800,
    crop_coords: Optional[tuple[int, int, int, int]] = None
) -> BytesIO:
    """
    Crop and resize image to fit within display dimensions (portrait: 480x800).

    Args:
        image_bytes: Raw image bytes
        target_width: Target width (default 480)
        target_height: Target height (default 800)
        crop_coords: Optional tuple (left, top, right, bottom) for precise cropping before resize.
                    Example: (100, 50, 500, 400) crops from (100,50) to (500,400)

    Returns:
        BytesIO object containing resized PNG image
    """
    image = Image.open(BytesIO(image_bytes))

    # Apply EXIF orientation before anything else so coordinates match what the frontend displays
    image = ImageOps.exif_transpose(image)

    image = image.convert('RGB')
    
    # Apply precise crop if coordinates provided
    if crop_coords is not None:
        left, top, right, bottom = crop_coords
        # Validate coordinates
        img_width, img_height = image.size
        if left < 0 or top < 0 or right > img_width or bottom > img_height:
            raise ValueError(f"Crop coordinates out of bounds. Image size: {img_width}x{img_height}")
        if left >= right or top >= bottom:
            raise ValueError("Invalid crop coordinates: left must be < right and top must be < bottom")
        
        image = image.crop(crop_coords)
    
    # Resize to fit within target dimensions while maintaining aspect ratio
    image.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
    
    # Save to BytesIO
    output = BytesIO()
    image.save(output, format='PNG', optimize=True)
    output.seek(0)
    
    return output


async def add_photo_to_gallery(gallery_name: str, file: UploadFile, crop_coords: tuple[int, int, int, int]) -> None: #TODO - move to database.py
    """Add photo to gallery and create different styles."""
    if file.filename is None:
        raise ValueError("Uploaded file must have a filename")
    
    file_contents = await file.read()
    
    try:
        validation_image = Image.open(BytesIO(file_contents))
        validation_image.verify()
    except Exception as e:
        raise ValueError(f"Uploaded file is not a valid image: {str(e)}")
    
    existing = database.list_photos_in_gallery(gallery_name, style="original")
    next_index = max(
        (int(Path(p.filename).stem.rsplit("_", 1)[-1]) for p in existing), default=-1
    ) + 1
    png_filename = f"img_{next_index}.png"
    
    processed = resize_to_display(file_contents, crop_coords=crop_coords)
    database.add_photo(processed, gallery_name, style="original", filename=png_filename)
   
    create_binary_photo(gallery_name, source_style="original", filename=png_filename)



def create_binary_style(gallery_name: str, style: str) -> None:
    """Create binary style for all photos in a gallery."""
    if style == "binary":
        raise ValueError("'binary' style will be generated from another style, cannot be used as source")
    
    photos = database.list_photos_in_gallery(gallery_name, style=style)
    for photo in photos:
        create_binary_photo(gallery_name, style, photo.filename)
        

def create_binary_photo(gallery_name: str, source_style: str, filename: str) -> None:
    """Create one binary image from a specific source-style image."""
    if source_style == "binary":
        raise ValueError("Cannot create binary photo from 'binary' source style")

    original_path = database.get_photo_path(gallery_name, source_style, filename)
    if not original_path.exists():
        raise FileNotFoundError(f"Source image not found: {original_path}")

    with open(original_path, 'rb') as f:
        image_data = f.read()

    image = Image.open(BytesIO(image_data))
    binary_data = get_image_data(image)
    colors = binary_data[:, 1::2] + 16 * binary_data[:, ::2]
    byte_seq = colors.tobytes()
    binary_filename = f"{filename.rsplit('.', 1)[0]}.bin"
    database.add_photo(BytesIO(byte_seq), gallery_name, style="binary", filename=binary_filename)
        


# 6-color palette for GDEP073E01 Spectra E6 display
palette = [
    (0, 0, 0),       # Black
    (255, 255, 255), # White
    (255, 255, 0),   # Yellow
    (255, 0, 0),     # Red
    (0, 0, 255),     # Blue
    (0, 255, 0),     # Green
]


def get_image_data(image: Image.Image, target_size: tuple[int, int] = (480, 800)) -> np.ndarray:
    """Convert a portrait image to the 6-color palette and return display-ready data.

    The image is padded to target_size (portrait: 480x800), then rotated 90° CW
    so the resulting array is 800x480 matching the display's native scan order.
    """
    image = image.convert('RGB')
    image.thumbnail(target_size, Image.Resampling.LANCZOS)

    # Center on portrait canvas with white background
    canvas = Image.new('RGB', target_size, (255, 255, 255))
    paste_x = (target_size[0] - image.width) // 2
    paste_y = (target_size[1] - image.height) // 2
    canvas.paste(image, (paste_x, paste_y))

    # Boost saturation to compensate for the limited 6-color palette
    canvas = ImageEnhance.Color(canvas).enhance(SATURATION_FACTOR)
    canvas = ImageEnhance.Contrast(canvas).enhance(CONTRAST_FACTOR)  # Optional: boost contrast for better dithering results

    # Rotate 90° CW so 480x800 portrait becomes 800x480 for the display hardware
    image = canvas.transpose(Image.Transpose.ROTATE_270)

    palette_img = Image.new('P', (1, 1))
    palette_img.putpalette([col for p in palette for col in p] + [0] * (256 - len(palette)) * 3)
    image = image.quantize(palette=palette_img, dither=Image.Dither.FLOYDSTEINBERG)
    image_data = np.array(image)
    # Number 4 is not used in Spectra, blue and green are 5 and 6
    image_data = np.where(image_data < 4, image_data, image_data + 1)
    return image_data


if __name__ == "__main__":
    source_dir = "photos"
    dest_dir = "ready"
    for filename in os.listdir(source_dir):
        print(f"Processing {filename}")
        image_data = get_image_data(Image.open(f"{source_dir}/{filename}"))
        colors = image_data[:, 1::2] + 16 * image_data[:, ::2]
        byte_seq = colors.tobytes()
        dest_fullname = f'{dest_dir}/{filename.split(".")[0]}.bin'
        with open(dest_fullname, 'wb') as f:
            f.write(byte_seq)
