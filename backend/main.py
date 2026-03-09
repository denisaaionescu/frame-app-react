"""FastAPI entry point & React routing."""

import os
import asyncio
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from core import database, image_processor, frame_worker
from drivers.display_interface import get_display_driver
from contextlib import asynccontextmanager
from data_models.models import *

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic for the application."""
    # Initialize driver BEFORE starting event loop tasks (blocking init)

    print("Initializing settings")
    # Ensure settings file exists with defaults
    if not database.SETTINGS_FILE.exists():
        database.save_settings(SettingsModel(
            displayed_gallery= database.get_all_galleries()[0] if database.get_all_galleries() else "",
            displayed_style="original",
            displayed_image="img_-1",
            timer_seconds=20,
            display_continuous_image=False
        ))

    print("Initializing display driver...")
    driver = get_display_driver()
    
    # Start background worker as async task
    worker_task = asyncio.create_task(frame_worker.frame_worker(driver))
    print("Application started")
    
    yield  # App runs here
    
    # Cleanup on shutdown
    print("Shutting down...")
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    driver.display_sleep()
    print("Shutdown complete")    

app = FastAPI(title="eInk Frame API", version="1.0.0", lifespan=lifespan)

# CORS middleware for development (when using separate Node server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO Adjust in production to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# API Routes
# ============================================================================


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.get("/api/worker/status")
async def get_worker_status():
    """Get current worker status."""
    return await frame_worker.get_worker_status()


@app.post("/api/worker/pause")
async def pause_worker():
    """Pause the frame worker."""
    await frame_worker.set_worker_state("PAUSED")
    return {"status": "paused"}


@app.post("/api/worker/resume")
async def resume_worker():
    """Resume the frame worker."""
    await frame_worker.set_worker_state("RUNNING")
    return {"status": "running"}


@app.post("/api/worker/refresh")
async def force_refresh():
    """Force immediate frame refresh."""
    await frame_worker.force_refresh()
    return {"status": "refresh triggered"}


# ============================================================================
# Request Body Models
# ============================================================================

class GalleryCreate(BaseModel):
    name: str

class GalleryRename(BaseModel):
    new_name: str


# ============================================================================
# Gallery Management API
# ============================================================================

@app.get("/api/galleries")
async def get_galleries():
    """List all galleries."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        galleries = database.get_all_galleries()
        return {"galleries": galleries}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Photos directory not found")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/create")
async def create_gallery(gallery_name: str):
    """Create a new gallery."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        database.create_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' created successfully"}
    except FileExistsError:
        raise HTTPException(status_code=400, detail="Gallery already exists")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/delete")
async def delete_gallery(gallery_name: str):
    """Delete a gallery."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        database.delete_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' deleted successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/rename")
async def rename_gallery(gallery_name: str, data: GalleryRename):
    """Rename a gallery."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        database.rename_gallery(gallery_name, data.new_name)
        return {"message": f"Gallery renamed from '{gallery_name}' to '{data.new_name}' successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    except FileExistsError:
        raise HTTPException(status_code=400, detail="New gallery name already exists")
    finally:
        await frame_worker.set_worker_state("RUNNING")


# ============================================================================
# Photo Management API 
# ============================================================================

@app.get("/api/galleries/{gallery_name}/photos")
async def list_photos(gallery_name: str):
    """List all photos with metadata for a specific gallery."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        photos = database.list_photos_in_gallery(gallery_name)
        return {"photos": photos}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    finally:
        await frame_worker.set_worker_state("RUNNING")

    
@app.get("/api/galleries/{gallery_name}/photos/{filename}")
async def get_photo(gallery_name: str, filename: str, style: str = "original"):
    """Get a photo file. Style can be 'original' or 'frame'."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        photo_path = database.get_photo_path(gallery_name, style, filename)
        if not photo_path.exists():
            raise HTTPException(status_code=404, detail="Photo not found")
        return FileResponse(photo_path, headers={"Cache-Control": "no-cache"})
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery or photo not found")
    finally:
        await frame_worker.set_worker_state("RUNNING")

    
@app.post("/api/galleries/{gallery_name}/photos/{filename}/delete")
async def delete_photo(gallery_name: str, filename: str):
    """Delete a photo by filename."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        database.delete_photo(filename, gallery_name)
        return {"message": f"Photo '{filename}' deleted from gallery '{gallery_name}' successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Photo not found")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/photos/upload")
async def upload_photo(
    gallery_name: str,
    file: UploadFile,
    crop_left: int,
    crop_top: int,
    crop_right: int,
    crop_bottom: int,
):
    """Upload a photo to a specific gallery.
    
    The multipart/form-data body must include:
    - file: image binary
    - crop_left, crop_top, crop_right, crop_bottom: integer pixel coordinates
      in the natural (original) image coordinate space defining the crop region.
    """
    crop_coords = (crop_left, crop_top, crop_right, crop_bottom)
    try:
        await frame_worker.set_worker_state("PAUSED")
        await image_processor.add_photo_to_gallery(gallery_name, file, crop_coords)
        return {"message": f"Photo '{file.filename}' uploaded to gallery '{gallery_name}' successfully"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload photo: {str(e)}")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.get("/api/settings")
async def get_settings():
    """Get current display settings."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        settings = database.get_settings()
        return settings
    except FileNotFoundError as fe:
        raise HTTPException(status_code=404, detail=f"Settings not found: {str(fe)}")
    finally:
        await frame_worker.set_worker_state("RUNNING")


@app.post("/api/settings/update")
async def update_settings(settings: SettingsModel = database.get_settings()):
    """Update display settings."""
    try:
        await frame_worker.set_worker_state("PAUSED")
        
        previous_settings = frame_worker.worker_state.settings

        if settings.displayed_image != previous_settings.displayed_image:
            settings.displayed_image = settings.displayed_image.rsplit(".", 1)[0]

        if ((settings.displayed_gallery != previous_settings.displayed_gallery) or 
              (settings.displayed_style != previous_settings.displayed_style)):
            settings.displayed_image = "img_-1" 

        settings.timer_seconds = max(10, settings.timer_seconds)
      
        database.save_settings(settings)
        return {"message": "Settings updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {str(e)}")
    finally:
        await frame_worker.set_worker_state("RUNNING")



# ============================================================================
# Static File Serving & React SPA Catch-All
# ============================================================================

# Serve static assets efficiently (CSS, JS, images)
# This should be placed BEFORE the catch-all route
build_dir = os.path.join(os.path.dirname(__file__), "frontend_build")
if os.path.exists(build_dir):
    app.mount("/assets", StaticFiles(directory=f"{build_dir}/assets"), name="assets")


# Catch-all route to serve React app and handle client-side routing
# ⚠️ This MUST be the LAST route registered
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    """Serve React SPA for all non-API routes"""
    file_path = os.path.join(build_dir, full_path)

    if os.path.exists(file_path) and full_path != "":
        return FileResponse(file_path)

    return FileResponse(os.path.join(build_dir, "index.html"))
