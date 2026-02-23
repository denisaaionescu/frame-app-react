"""FastAPI entry point & React routing."""

import os
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from core import database, image_processor, frame_worker
import threading
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    t = threading.Thread(target=frame_worker.frame_worker, daemon=True)
    t.start()
    yield

    pass    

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
def health():
    """Health check endpoint"""
    return {"status": "ok"}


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
def get_galleries():
    """List all galleries."""
    try:
        frame_worker.set_worker_state("PAUSED")
        galleries = database.get_all_galleries()
        return {"galleries": galleries}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Photos directory not found")
    finally:
        frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/create")
def create_gallery(gallery_name: str):
    """Create a new gallery."""
    try:
        frame_worker.set_worker_state("PAUSED")
        database.create_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' created successfully"}
    except FileExistsError:
        raise HTTPException(status_code=400, detail="Gallery already exists")
    finally:
        frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/delete")
def delete_gallery(gallery_name: str):
    """Delete a gallery."""
    try:
        frame_worker.set_worker_state("PAUSED")
        database.delete_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' deleted successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    finally:
        frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/rename")
def rename_gallery(gallery_name: str, data: GalleryRename):
    """Rename a gallery."""
    try:
        frame_worker.set_worker_state("PAUSED")
        database.rename_gallery(gallery_name, data.new_name)
        return {"message": f"Gallery renamed from '{gallery_name}' to '{data.new_name}' successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    except FileExistsError:
        raise HTTPException(status_code=400, detail="New gallery name already exists")
    finally:
        frame_worker.set_worker_state("RUNNING")


# ============================================================================
# Photo Management API 
# ============================================================================

@app.get("/api/galleries/{gallery_name}/photos")
def list_photos(gallery_name: str):
    """List all photos with metadata for a specific gallery."""
    try:
        frame_worker.set_worker_state("PAUSED")
        photos = database.list_photos_in_gallery(gallery_name)
        return {"photos": photos}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    finally:
        frame_worker.set_worker_state("RUNNING")

    
@app.get("/api/galleries/{gallery_name}/photos/{filename}")
def get_photo(gallery_name: str, filename: str, style: str = "original"):
    """Get a photo file. Style can be 'original' or 'frame'."""
    try:
        frame_worker.set_worker_state("PAUSED")
        photo_path = database.get_photo_path(gallery_name, style, filename)
        if not photo_path.exists():
            raise HTTPException(status_code=404, detail="Photo not found")
        return FileResponse(photo_path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery or photo not found")
    finally:
        frame_worker.set_worker_state("RUNNING")

    
@app.post("/api/galleries/{gallery_name}/photos/{filename}/delete")
def delete_photo(gallery_name: str, filename: str):
    """Delete a photo by filename."""
    try:
        frame_worker.set_worker_state("PAUSED")
        database.delete_photo(filename, gallery_name)
        return {"message": f"Photo '{filename}' deleted from gallery '{gallery_name}' successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Photo not found")
    finally:
        frame_worker.set_worker_state("RUNNING")


@app.post("/api/galleries/{gallery_name}/photos/upload")
async def upload_photo(gallery_name: str, file: UploadFile):
    """Upload a photo to a specific gallery."""
    try:
        frame_worker.set_worker_state("PAUSED")
        await image_processor.add_photo_to_gallery(gallery_name, file)
        return {"message": f"Photo '{file.filename}' uploaded to gallery '{gallery_name}' successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload photo: {str(e)}")
    finally:
        frame_worker.set_worker_state("RUNNING")


# ============================================================================
# Static File Serving & React SPA Catch-All
# ============================================================================

# Serve static assets efficiently (CSS, JS, images)
# This should be placed BEFORE the catch-all route
build_dir = "frontend_build"
# if os.path.exists(build_dir): TODO
#     app.mount("/assets", StaticFiles(directory=f"{build_dir}/assets"), name="assets")


# Catch-all route to serve React app and handle client-side routing
# ⚠️ This MUST be the LAST route registered
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    """Serve React SPA for all non-API routes"""
    file_path = os.path.join("backend",build_dir, full_path)

    if os.path.exists(file_path) and full_path != "":
        return FileResponse(file_path)

    return FileResponse(os.path.join(build_dir, "index.html"))
