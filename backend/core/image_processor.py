"""Dithering & Spectra 6 logic."""
import os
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
    
    image = Image.open(BytesIO(file_contents))

    image_data = get_image_data(image)

    colors = image_data[:, 1::2] + 16 * image_data[:, ::2]
    byte_seq = colors.tobytes()

    base_name = file.filename.rsplit('.', 1)[0] if '.' in file.filename else file.filename
    png_filename = f"{base_name}.png"
    binary_filename = f"{base_name}.bin"
    
    database.add_photo(BytesIO(byte_seq), gallery_name, style="binary", filename=binary_filename)

    original_bytes = resize_to_display(file_contents) #TODO - add crop coords from UI support 
    database.add_photo(original_bytes, gallery_name, style="original", filename=png_filename)
    
    original_bytes.seek(0)
    dithered_bytes = dither_for_spectra6(original_bytes)
    database.add_photo(dithered_bytes, gallery_name, style="frame", filename=png_filename)


def convert_to_spectra6_bin(input_path, output_path):
    """
    Converts a PNG to a 4-bit packed binary file for Spectra 6.
    Hardware indices: 0=Black, 1=White, 2=Green, 3=Blue, 4=(Gap/Red), 5=Yellow.
    Note: Check your specific driver; usually 4 is skipped or maps to Red.
    """
    # 1. Load the dithered image (assumed 800x480)
    img = Image.open(input_path).convert("RGB")
    width, height = img.size
    
    # 2. Define the Palette to Hardware Index Map
    # You must ensure your dithering logic uses these exact RGB values.
    colors = [
        (0, 0, 0),       # Index 0: Black
        (255, 255, 255), # Index 1: White
        (0, 255, 0),     # Index 2: Green
        (0, 0, 255),     # Index 3: Blue
        (255, 0, 0),     # Index 4: Red (The 'Gap' in some controllers)
        (255, 255, 0)    # Index 5: Yellow
    ]

    def get_color_index(pixel):
        try:
            return colors.index(pixel)
        except ValueError:
            # Fallback for anti-aliasing artifacts
            return 1 # Default to White

    pixels = np.array(img).reshape(-1, 3)
    packed_data = bytearray()

    # 3. Pack 2 pixels per byte (4 bits each)
    # Byte structure: [Pixel N (High 4 bits) | Pixel N+1 (Low 4 bits)]
    for i in range(0, len(pixels), 2):
        p1 = get_color_index(pixels[i])
        p2 = get_color_index(pixels[i+1])
        
        # Shift p1 to the high nibble and OR with p2 in the low nibble
        packed_byte = (p1 << 4) | (p2 & 0x0F)
        packed_data.append(packed_byte)

    # 4. Save the binary file
    with open(output_path, "wb") as f:
        f.write(packed_data)
    
    print(f"Success: {output_path} created ({len(packed_data)} bytes)")




################################################################
#Varianta github
################################################################

# 6-color palette for GDEP073E01 Spectra E6 display
palette = [
    (0, 0, 0),       # Black
    (255, 255, 255), # White
    (255, 255, 0),   # Yellow
    (255, 0, 0),     # Red
    (0, 0, 255),     # Blue
    (0, 255, 0),     # Green
]


def resize_and_truncate(image, target_size=(800, 480)):
    """Resize the image to fit the target size and truncate symmetrically"""
    # Calculate the aspect ratio
    aspect_ratio = image.width / image.height
    target_aspect_ratio = target_size[0] / target_size[1]

    # Resize the image proportionally
    if aspect_ratio > target_aspect_ratio:
        # Resize by height and then truncate the width symmetrically
        resized_image = image.resize((int(target_size[1] * aspect_ratio), target_size[1]), Image.Resampling.LANCZOS)
        left_margin = (resized_image.width - target_size[0]) // 2
        right_margin = (resized_image.width - target_size[0] + 1) // 2
        top_margin = 0
        bottom_margin = 0

    else:
        # Resize by width and then truncate the height symmetrically
        resized_image = image.resize((target_size[0], int(target_size[0] / aspect_ratio)), Image.Resampling.LANCZOS)
        left_margin = 0
        right_margin = 0
        top_margin = (resized_image.height - target_size[1]) // 2
        bottom_margin = (resized_image.height - target_size[1] + 1) // 2

    # Truncate symmetrically from both sides to fit the target size
    truncated_image = resized_image.crop((left_margin, top_margin, resized_image.width - right_margin, resized_image.height - bottom_margin))
    return truncated_image


def get_image_data(image: Image.Image):
    """Resize and convert an image to the 7-color palette and return the image data"""

    # image = image.resize((800, 480))
    image = resize_and_truncate(image)
    palette_img = Image.new('P', (1, 1))
    palette_img.putpalette([col for p in palette for col in p] + [0] * (256 - len(palette)) * 3)
    # Convert the image to the custom palette
    image = image.convert('RGB').quantize(palette=palette_img)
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
