"""FastAPI entry point & React routing."""

import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from core import database

app = FastAPI(title="eInk Frame API", version="1.0.0")

# CORS middleware for development (when using separate Node server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO Adjust in production to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Startup/Shutdown Events (for resource management)
# ============================================================================


@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup (database connections, etc.)"""
    pass  # Add your initialization code here


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup resources on shutdown"""
    pass  # Add your cleanup code here


# ============================================================================
# API Routes
# ============================================================================


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.get("/api/get_galleries")
def get_galleries():
    try:
        galleries = database.get_all_galleries()
        return {"galleries": galleries}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Photos directory not found")


@app.post("/api/create_gallery/{gallery_name}")
def create_gallery(gallery_name: str):
    try:
        database.create_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' created successfully"}
    except FileExistsError:
        raise HTTPException(status_code=400, detail="Gallery already exists")


@app.post("/api/delete_gallery/{gallery_name}")
def delete_gallery(gallery_name: str):
    try:
        database.delete_gallery(gallery_name)
        return {"message": f"Gallery '{gallery_name}' deleted successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")


@app.post("/api/rename_gallery/{gallery_name}")
def rename_gallery(gallery_name: str, new_name: str):
    try:
        database.rename_gallery(gallery_name, new_name)
        return {"message": f"Gallery renamed from '{gallery_name}' to '{new_name}' successfully"}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Gallery not found")
    except FileExistsError:
        raise HTTPException(status_code=400, detail="New gallery name already exists")


@app.get("/api/photos/{gallery_name}/{style}")
def get_photo_filenames(gallery_name: str, style: str):
    gallery_path = os.path.join("photos/", gallery_name)
    if not os.path.exists(gallery_path) or not os.path.isdir(gallery_path):
        raise HTTPException(status_code=404, detail="Gallery not found")
    elif style not in ["blackwhite", "grayscale"]:
        raise HTTPException(status_code=400, detail="Invalid style")

    gallery_path = os.path.join(gallery_path, style)

    if not os.path.exists(gallery_path) or not os.path.isdir(gallery_path):
        raise HTTPException(status_code=404, detail="Style not found in gallery")

    photos = []
    for entry in os.listdir(gallery_path):
        if os.path.isfile(os.path.join(gallery_path, entry)):
            photos.append(entry)
    return {"gallery": gallery_name, "style": style, "photos": photos}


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
    file_path = os.path.join(build_dir, full_path)

    if os.path.exists(file_path) and full_path != "":
        return FileResponse(file_path)

    return FileResponse(os.path.join(build_dir, "index.html"))
