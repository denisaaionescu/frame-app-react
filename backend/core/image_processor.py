"""Dithering & Spectra 6 logic."""
from typing import Optional
from fastapi import UploadFile
from PIL import Image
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


def find_closest_palette_color(pixel: tuple) -> tuple:
    """Find the closest color in the Spectra 6 palette to the given RGB pixel."""
    min_distance = float('inf')
    closest_color = SPECTRA_6_PALETTE[0]
    
    for palette_color in SPECTRA_6_PALETTE:
        # Calculate Euclidean distance in RGB space
        distance = sum((p - c) ** 2 for p, c in zip(pixel, palette_color))
        if distance < min_distance:
            min_distance = distance
            closest_color = palette_color
    
    return closest_color


async def dither_photo(file: UploadFile) -> BytesIO:
    """
    Apply Floyd-Steinberg dithering to convert image to Spectra 6 color palette.
    Optimized for ACeP (Advanced Color ePaper) displays.
    
    Args:
        file: Uploaded image file
    
    Returns:
        BytesIO object containing dithered PNG image
    """
    # Read file contents
    contents = await file.read()
    
    # Read the uploaded file into PIL Image from bytes
    image = Image.open(BytesIO(contents))
    
    # Convert to RGB if needed (handles RGBA, P, grayscale, etc.)
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Convert to numpy array for efficient pixel manipulation
    img_array = np.array(image, dtype=np.float32)
    height, width = img_array.shape[:2]
    
    # Floyd-Steinberg dithering with Spectra 6 palette
    for y in range(height):
        for x in range(width):
            old_pixel = tuple(img_array[y, x].astype(int))
            new_pixel = find_closest_palette_color(old_pixel)
            img_array[y, x] = new_pixel
            
            # Calculate quantization error
            quant_error = img_array[y, x] - np.array(old_pixel, dtype=np.float32)
            
            # Distribute error to neighboring pixels (Floyd-Steinberg matrix)
            if x + 1 < width:
                img_array[y, x + 1] -= quant_error * 7/16
            if y + 1 < height:
                if x > 0:
                    img_array[y + 1, x - 1] -= quant_error * 3/16
                img_array[y + 1, x] -= quant_error * 5/16
                if x + 1 < width:
                    img_array[y + 1, x + 1] -= quant_error * 1/16
    
    # Convert back to PIL Image
    img_array = np.clip(img_array, 0, 255).astype(np.uint8)
    dithered = Image.fromarray(img_array, mode='RGB')
    
    # Save to BytesIO
    output = BytesIO()
    dithered.save(output, format='PNG', optimize=True)
    output.seek(0)  # Reset pointer to beginning
    
    return output


def dither_photo_from_bytes(file_bytes: BytesIO) -> BytesIO:
    """
    Apply Floyd-Steinberg dithering to convert image to Spectra 6 color palette.
    Works with BytesIO objects (synchronous).
    
    Args:
        file_bytes: BytesIO object containing image data
    
    Returns:
        BytesIO object containing dithered PNG image
    """
    # Read the image from BytesIO
    image = Image.open(file_bytes)
    
    # Convert to RGB if needed (handles RGBA, P, grayscale, etc.)
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Convert to numpy array for efficient pixel manipulation
    img_array = np.array(image, dtype=np.float32)
    height, width = img_array.shape[:2]
    
    # Floyd-Steinberg dithering with Spectra 6 palette
    for y in range(height):
        for x in range(width):
            old_pixel = tuple(img_array[y, x].astype(int))
            new_pixel = find_closest_palette_color(old_pixel)
            img_array[y, x] = new_pixel
            
            # Calculate quantization error
            quant_error = img_array[y, x] - np.array(old_pixel, dtype=np.float32)
            
            # Distribute error to neighboring pixels (Floyd-Steinberg matrix)
            if x + 1 < width:
                img_array[y, x + 1] -= quant_error * 7/16
            if y + 1 < height:
                if x > 0:
                    img_array[y + 1, x - 1] -= quant_error * 3/16
                img_array[y + 1, x] -= quant_error * 5/16
                if x + 1 < width:
                    img_array[y + 1, x + 1] -= quant_error * 1/16
    
    # Convert back to PIL Image
    img_array = np.clip(img_array, 0, 255).astype(np.uint8)
    dithered = Image.fromarray(img_array, mode='RGB')
    
    # Save to BytesIO
    output = BytesIO()
    dithered.save(output, format='PNG', optimize=True)
    output.seek(0)  # Reset pointer to beginning
    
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
        file_for_dithering = BytesIO(resized_bytes.read())
        
        # Save dithered version (synchronous operation with BytesIO)
        dithered_file = dither_photo_from_bytes(file_for_dithering)
        base_name = original_filename.rsplit('.', 1)[0] if '.' in original_filename else original_filename
        dithered_filename = f"{base_name}.png"
        await database.add_photo(dithered_file, gallery_name, style="frame", filename=dithered_filename)
    except Exception as e:
        raise e