"""Dithering & Spectra 6 logic."""
from typing import Optional
from fastapi import UploadFile
from PIL import Image, ImageEnhance
from io import BytesIO
import numpy as np
from . import database

def dither_for_spectra6(image_bytes: BytesIO) -> BytesIO:
    """
    Converts a pre-cropped 800x480 RGB image into the 6-color Spectra 6 palette 
    with extra saturation and contrast for e-ink.
    """
    input_image = Image.open(image_bytes)
    
    if input_image.mode != "RGB":
        input_image = input_image.convert("RGB")

    enhancer_con = ImageEnhance.Contrast(input_image)
    input_image = enhancer_con.enhance(1.4)

    enhancer_col = ImageEnhance.Color(input_image)
    input_image = enhancer_col.enhance(1.6)

    palette_data = [
        0, 0, 0,
        255, 255, 255,
        0, 255, 0,
        0, 0, 255,
        255, 0, 0,
        255, 255, 0
    ]
    palette_data += [0] * (768 - len(palette_data))
    
    palette_image = Image.new('P', (1, 1))
    palette_image.putpalette(palette_data)
    
    dithered_image = input_image.quantize(palette=palette_image, dither=Image.Dither.FLOYDSTEINBERG)
    dithered_image = dithered_image.convert("RGB")
    
    output = BytesIO()
    dithered_image.save(output, format='PNG')
    output.seek(0)
    return output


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
    if file.filename is None:
        raise ValueError("Uploaded file must have a filename")
    
    file_contents = await file.read()
    
    try:
        validation_image = Image.open(BytesIO(file_contents))
        validation_image.verify()
    except Exception as e:
        raise ValueError(f"Uploaded file is not a valid image: {str(e)}")
    
    base_name = file.filename.rsplit('.', 1)[0] if '.' in file.filename else file.filename
    png_filename = f"{base_name}.png"
    
    original_bytes = resize_to_display(file_contents) #TODO - add crop coords from UI support 
    database.add_photo(original_bytes, gallery_name, style="original", filename=png_filename)
    
    original_bytes.seek(0)
    dithered_bytes = dither_for_spectra6(original_bytes)
    database.add_photo(dithered_bytes, gallery_name, style="frame", filename=png_filename)