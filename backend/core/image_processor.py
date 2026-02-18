"""Dithering & Spectra 6 logic."""
from typing import Optional
from fastapi import UploadFile
from PIL import Image, ImageEnhance
from io import BytesIO
import numpy as np
from . import database


# Spectra 6 (ACeP) color palette - 6 colors
# These are the exact RGB values supported by the display
SPECTRA_6_PALETTE = [
    (0, 0, 0),         # Black
    (255, 255, 255),   # White
    (0, 255, 0),       # Green
    (0, 0, 255),       # Blue
    (255, 0, 0),       # Red
    (255, 255, 0),     # Yellow
    (255, 128, 0),     # Orange
]


def dither_for_spectra6(input_image: Image.Image) -> Image.Image:
    """
    Converts a pre-cropped 800x480 RGB image into the 6-color Spectra 6 palette 
    with extra saturation and contrast for e-ink.
    """
    
    # 1. Ensure input is in RGB mode
    if input_image.mode != "RGB":
        input_image = input_image.convert("RGB")

    # --- ENHANCEMENT PIPELINE ---
    # Boost Contrast: Makes blacks blacker and colors stand out (1.3 = +30%)
    enhancer_con = ImageEnhance.Contrast(input_image)
    input_image = enhancer_con.enhance(1.4) 

    # Boost Color (Saturation): E-ink needs "loud" colors to register them well
    enhancer_col = ImageEnhance.Color(input_image)
    input_image = enhancer_col.enhance(1.6) 
    # ----------------------------

    # 2. Define the official Spectra 6 palette colors (RGB)
    palette_data = [
        0, 0, 0,          # Black
        255, 255, 255,    # White
        0, 255, 0,        # Green
        0, 0, 255,        # Blue
        255, 0, 0,        # Red
        255, 255, 0       # Yellow
    ]
    palette_data += [0] * (768 - len(palette_data))
    
    palette_image = Image.new('P', (1, 1))
    palette_image.putpalette(palette_data)
    
    # 3. Apply Floyd-Steinberg dithering
    dithered_image = input_image.quantize(palette=palette_image, dither=Image.Dither.FLOYDSTEINBERG)
    
    return dithered_image.convert("RGB")


def resize_to_display(
    image_bytes: bytes, 
    target_width: int = 800, 
    target_height: int = 480,
    crop_coords: Optional[tuple[int, int, int, int]] = None
) -> BytesIO:
    """
    Resize image to fit within display dimensions, with optional precise cropping.
    
    Args:
        image_bytes: Raw image bytes
        target_width: Target width (default 800)
        target_height: Target height (default 480)
        crop_coords: Optional tuple (left, top, right, bottom) for precise cropping before resize.
                    Example: (100, 50, 500, 400) crops from (100,50) to (500,400)
    
    Returns:
        BytesIO object containing resized PNG image
    """
    # Open image from bytes
    image = Image.open(BytesIO(image_bytes))
    
    # Convert to RGB if needed
    if image.mode not in ('RGB', 'L'):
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


async def add_photo_to_gallery(gallery_name: str, file: UploadFile) -> None:
    """Add photo to gallery and create different styles."""
    try:
        # Save original photo
        original_filename = file.filename
        if original_filename is None:
            raise ValueError("Uploaded file must have a filename")
        
        # Read file contents once into memory
        file_contents = await file.read()
        
        # Resize to 800x480 FIRST (before saving original)
        resized_bytes = resize_to_display(file_contents)
        
        # Save resized as original
        resized_bytes.seek(0)  # Reset pointer
        await database.add_photo(resized_bytes, gallery_name, style="original", filename=original_filename)
        
        # Create a new BytesIO from resized image for dithering
        resized_bytes.seek(0)  # Reset pointer
        # file_for_dithering = BytesIO(resized_bytes.read())
        file_for_dithering = Image.open(resized_bytes)  # Open as PIL Image for dithering function
        
        # Save dithered version (synchronous operation with BytesIO)
        # dithered_file = dither_photo_from_bytes(file_for_dithering)
        dithered_file = dither_for_spectra6(file_for_dithering)
        base_name = original_filename.rsplit('.', 1)[0] if '.' in original_filename else original_filename
        dithered_filename = f"{base_name}.png"
        dithered_bytes = BytesIO(dithered_file.tobytes())
        dithered_file.save(dithered_bytes, format='PNG')
        dithered_bytes.seek(0)
        await database.add_photo(dithered_bytes, gallery_name, style="frame", filename=dithered_filename)
    except Exception as e:
        raise e