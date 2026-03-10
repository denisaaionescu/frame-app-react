# Backend Code Review & Improvement Suggestions

> **Reviewer's note:** This document is written as a learning guide. Every suggestion here is an opportunity to level up — not a criticism. You've built something that actually works and runs on real hardware, which is already something to be proud of. Now let's make it more robust, secure, and easier to maintain.

---

## Table of Contents
1. [data_models/](#1-data_models)
2. [core/database.py](#2-coredatabasepy)
3. [core/image_processor.py](#3-coreimage_processorpy)
4. [core/frame_worker.py](#4-coreframe_workerpy)
5. [drivers/](#5-drivers)
6. [main.py](#6-mainpy)
7. [Whole Backend View](#7-whole-backend-view)

---

## 1. `data_models/`

This is the foundation of your data layer. Getting it right here saves you from fixing bugs in five other places later.

### 1.1 Use `datetime` instead of `str` for timestamps

**Current code:**
```python
class PhotoMetadataModel(BaseModel):
    uploaded: str  # ISO format datetime string
```

**The issue:** You're storing a datetime as a plain string and leaving the burden of interpretation to every consumer of this field. Pydantic already knows how to handle `datetime` natively.

**What to do instead:**
```python
from datetime import datetime

class PhotoMetadataModel(BaseModel):
    uploaded: datetime
```

Pydantic will serialize/deserialize this correctly to/from JSON, your editor will offer type hints, and any code that needs to compare dates won't have to parse strings first. Think of it as letting the type system do the work for you.

---

### 1.2 Default values in `SettingsModel` should be meaningful

**Current code:**
```python
class SettingsModel(BaseModel):
    displayed_gallery: str = ""
    displayed_style: str = ""
    displayed_image: str = ""
```

**The issue:** Empty strings as defaults create a "is this empty because nothing was set, or because it genuinely is empty?" ambiguity throughout your codebase. You've already noticed this — there's a `style = style if style != "" else "original"` guard in `database.py` because of it.

**What to do instead:**
```python
class SettingsModel(BaseModel):
    displayed_gallery: str = ""
    displayed_style: str = "original"
    displayed_image: str = "img_-1"
```

Or, even better, use `Optional[str] = None` and be explicit about "not set". Then your guard logic lives in one place (the model) rather than scattered around the codebase.

---

### 1.3 Enforce `timer_seconds` minimum at the model level

**Current code:**
```python
class SettingsModel(BaseModel):
    timer_seconds: int = 1800
```
The minimum of 10 seconds is enforced in `main.py`:
```python
settings.timer_seconds = max(10, settings.timer_seconds)
```

**The issue:** Validation logic scattered outside the model means it can be bypassed by any code that calls `save_settings` directly without going through the API route.

**What to do instead:**
```python
from pydantic import field_validator

class SettingsModel(BaseModel):
    timer_seconds: int = 1800

    @field_validator("timer_seconds")
    @classmethod
    def timer_must_be_at_least_10(cls, v: int) -> int:
        if v < 10:
            raise ValueError("timer_seconds must be at least 10")
        return v
```

The model is the single source of truth for its own constraints. This is one of the main reasons Pydantic exists.

---

### 1.4 Avoid wildcard imports

**Current code (seen in `database.py`, `main.py`):**
```python
from data_models.models import *
```

**The issue:** Wildcard imports make it impossible to know where a name comes from without searching the entire project. They also risk silently shadowing built-ins or other imports.

**What to do instead:**
```python
from data_models.models import SettingsModel, PhotoMetadataModel, MetadataModel
```

Being explicit is a gift to your future self and to anyone else reading the code.

---

## 2. `core/database.py`

This module is doing real work and is mostly clean. But there are a few things that could bite you hard in production.

### 2.1 Path traversal security vulnerability

**Current code:**
```python
def get_photo_path(gallery_name: str, style: str, filename: str) -> Path:
    return PHOTOS_DIR / gallery_name / style / filename
```

**The issue:** `gallery_name` arrives from user-supplied URL path parameters. A malicious request like `GET /api/galleries/../../etc/passwd/photos/` would construct a path outside your data directory. This is a classic **Path Traversal** attack (OWASP A01).

**What to do instead — validate every user-supplied path component:**
```python
import re

SAFE_NAME_RE = re.compile(r'^[a-zA-Z0-9_\-]+$')

def _validate_safe_name(name: str, label: str) -> None:
    if not SAFE_NAME_RE.match(name):
        raise ValueError(f"Invalid {label}: '{name}'")

def get_photo_path(gallery_name: str, style: str, filename: str) -> Path:
    _validate_safe_name(gallery_name, "gallery name")
    _validate_safe_name(style, "style")
    # filename may have an extension, so validate stem separately
    path = PHOTOS_DIR / gallery_name / style / filename
    # Double-check the resolved path stays within PHOTOS_DIR
    path.resolve().relative_to(PHOTOS_DIR.resolve())  # raises ValueError if outside
    return path
```

Apply this same validation to `gallery_name` in every function that accepts it. You should add it to `main.py` route handlers too. This is non-negotiable security hygiene.

---

### 2.2 `PROJECT_ROOT` resolution is fragile

**Current code:**
```python
PROJECT_ROOT = Path(__file__).parent.parent.parent
```

**The issue:** This relies on the file being exactly three directories deep. Move or refactor the module structure and it silently points somewhere wrong.

**What to do instead:**
```python
# Use an environment variable for the data directory, with a sensible fallback
DATA_DIR = Path(os.getenv("DATA_DIR", "backend/data")).resolve()
```

Or anchor it to a known project marker (like a `pyproject.toml`). Using `.resolve()` also ensures you're never working with a relative path accidentally.

---

### 2.3 `rename_gallery` doesn't update metadata

**Current code:**
```python
def rename_gallery(old_name: str, new_name: str) -> None:
    old_path = PHOTOS_DIR / old_name
    new_path = PHOTOS_DIR / new_name
    ...
    old_path.rename(new_path)
```

**The issue:** The filesystem directory is renamed, but every `PhotoMetadataModel` entry still has `gallery: old_name`. After rename, your metadata is out of sync with the filesystem — photos will appear to belong to a gallery that no longer exists.

**What to do instead:**
```python
def rename_gallery(old_name: str, new_name: str) -> None:
    old_path = PHOTOS_DIR / old_name
    new_path = PHOTOS_DIR / new_name
    if not old_path.exists() or not old_path.is_dir():
        raise FileNotFoundError("Gallery not found")
    if new_path.exists():
        raise FileExistsError("New gallery name already exists")

    # Update metadata first, before touching the filesystem
    metadata = get_metadata()
    for photo in metadata.photos:
        if photo.gallery == old_name:
            photo.gallery = new_name
    save_metadata(metadata)

    old_path.rename(new_path)
```

Always ask yourself: "if this crashes halfway through, what state is the data in?" Updating metadata before the filesystem rename means a crash leaves metadata pointing to the old (still-existing) directory — recoverable. The reverse leaves you with a renamed directory and stale metadata — much harder to recover from.

---

### 2.4 JSON writes are not atomic

**Current code:**
```python
def save_json(filepath: Path, data: Any) -> None:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
```

**The issue:** If the process crashes mid-write, you get a corrupted (half-written) JSON file. On a Raspberry Pi that might lose power unexpectedly, this will happen eventually.

**What to do instead — write to a temp file then atomically replace:**
```python
import tempfile

def save_json(filepath: Path, data: Any) -> None:
    dir_path = filepath.parent
    with tempfile.NamedTemporaryFile(
        "w", dir=dir_path, delete=False, suffix=".tmp", encoding="utf-8"
    ) as tmp:
        json.dump(data, tmp, indent=2, ensure_ascii=False)
        tmp_path = Path(tmp.name)
    tmp_path.replace(filepath)  # atomic on POSIX systems
```

`Path.replace()` is atomic on Linux — either the old file exists, or the new file exists, never a half-written one.

---

### 2.5 Binary photo metadata is stored redundantly

**The issue:** `add_photo` is called for both `"original"` and `"binary"` style photos, meaning your `metadata.json` contains entries for every binary `.bin` file. The binary files are derived artifacts — they're always reconstructable from the originals. Storing them in metadata doubles the metadata size and creates another sync point that can get out of date.

**Suggestion:** Only store `"original"` style entries in metadata. Binary files can be discovered by convention (same stem, `.bin` extension, in the `binary/` subdirectory). This is a bigger refactor, but worth noting as a design direction.

---

## 3. `core/image_processor.py`

This is where the interesting display-specific logic lives. There are a few rough edges to clean up.

### 3.1 Conflicting resize functions doing similar jobs

**The issue:** You have two resize functions:
- `resize_to_display()` — used when uploading a photo (crops then thumbnails)
- `resize_and_truncate()` — used when generating binary data (resizes and center-crops)

They solve the same problem with different approaches. Over time this will lead to confusion about which one to use and why.

**Suggestion:**  Consolidate into one well-documented function. The `resize_to_display` path (crop first, then resize) is the better design since the crop coordinates come from the user's deliberate selection in the frontend. The `resize_and_truncate` approach is a fallback auto-crop — if you still need it, keep it but name the distinction clearly.

---

### 3.2 Suspicious dimension order in `get_image_data`

**Current code:**
```python
image = resize_and_truncate(image, target_size=(480, 800))
```

**The issue:** Your display is `DISPLAY_WIDTH = 800, DISPLAY_HEIGHT = 480`. You have constants defined for this at the top of `spi_driver.py`. Yet here you're calling `resize_and_truncate` with `(480, 800)` — which, inside that function, is treated as `(width=480, height=800)`. This is either an intentional rotation or a latent bug.

**Suggestion:** Use the constants and be explicit:
```python
# If the display is portrait-mounted, document that clearly
image = resize_and_truncate(image, target_size=(DISPLAY_WIDTH, DISPLAY_HEIGHT))
```
And move `DISPLAY_WIDTH`/`DISPLAY_HEIGHT` out of `spi_driver.py` into a shared `config.py` so they can be imported by `image_processor.py` without creating a circular dependency on hardware driver code.

---

### 3.3 PIL's `verify()` has a side effect you need to know about

**Current code:**
```python
validation_image = Image.open(BytesIO(file_contents))
validation_image.verify()
```

**The issue:** After calling `.verify()`, the image object is consumed and cannot be used again. You're getting away with it because you re-open from `file_contents` bytes later — but this is a subtle footgun. Also, `.verify()` only checks file integrity, not that the image is safe to process (e.g., a decompression bomb).

**What to do instead:**
```python
# For integrity check, verify is fine but document why you reopen:
try:
    Image.open(BytesIO(file_contents)).verify()  # consumed after this
except Exception as e:
    raise ValueError(f"Uploaded file is not a valid image: {e}")

# Add a size sanity check to prevent decompression bombs
with Image.open(BytesIO(file_contents)) as img:
    if img.width * img.height > 100_000_000:  # 100 megapixels
        raise ValueError("Image is too large to process")
```

---

### 3.4 Unresolved `TODO` comment

**Current code:**
```python
async def add_photo_to_gallery(...): #TODO - move to database.py
```

**The suggestion:** TODOs in code are like IOUs — they accumulate interest. If you decide this function belongs in `database.py`, move it. If you decide it belongs in `image_processor.py` (which makes more sense, since it does image processing), remove the comment. Either way, resolve it: stale TODOs make future readers wonder if the code is in an unfinished state.

---

### 3.5 Remove the `if __name__ == "__main__"` development block

**Current code:**
```python
if __name__ == "__main__":
    source_dir = "photos"
    dest_dir = "ready"
    for filename in os.listdir(source_dir):
        ...
```

**The issue:** This is leftover from early development. It has hardcoded paths, uses `os.listdir` directly, and imports `os` only for this block. Production modules shouldn't double as scripts.

**Suggestion:** Delete it, or move it to a dedicated `scripts/` directory with proper argument parsing if you still need it.

---

## 4. `core/frame_worker.py`

The worker architecture is thoughtful — using `asyncio` alongside FastAPI is the right call. But there are concurrency details that need tightening.

### 4.1 `WorkerState.settings` is accessed outside the lock

**Current code:**
```python
class WorkerState:
    def __init__(self):
        self.settings = database.get_settings()
        self.lock = asyncio.Lock()

    async def set_running(self, value: bool) -> None:
        async with self.lock:
            self.running = value
```

**The issue:** `running` is protected by the lock, but `settings` and `refresh_event` are read and written freely from both the worker loop and the API handlers without holding the lock. In an asyncio program, a context switch can happen at any `await` point — so `worker_state.settings = database.get_settings()` in the worker loop, and `worker_state.settings` read in an API handler, can interleave.

**Suggestion:** Either protect `settings` within the lock too, or (simpler) accept that since Python's GIL protects object reads/writes from corruption, the worst case with asyncio is a stale read — and document that explicitly. The more robust solution is to add `get_settings()` and `set_settings()` methods to `WorkerState` that go through the lock, just like you did for `running`.

---

### 4.2 `get_next_photo` has side effects and is hard to reason about

**Current code:**
```python
async def get_next_photo() -> bytes:
    previous_settings = worker_state.settings
    worker_state.settings = database.get_settings()
    # ... decides next photo, mutates worker_state.settings.displayed_image,
    # ... calls database.save_settings()
```

**The issue:** This function: reads global state, computes the next photo, mutates global state, writes to disk, and reads from disk — all in one go. If anything throws partway through, settings may be partially updated. It's also impossible to unit test without a real filesystem.

**Suggestion:** Break out the pure logic (given a list of photos and a current image, which is next?) into a standalone helper:
```python
def _compute_next_index(
    photos: list,
    current_stem: str,
    continuous: bool,
) -> int:
    current_index = next(
        (i for i, p in enumerate(photos) if Path(p.filename).stem == current_stem),
        None,
    )
    if continuous and current_index is not None:
        return current_index
    return (current_index + 1) % len(photos) if current_index is not None else 0
```

Pure functions with no side effects are easy to test, easy to understand, and easy to reuse.

---

### 4.3 Commented-out dead code

**Current code:**
```python
print("Frame updated successfully")
# worker_state.settings.displayed_image = f"img_{int(worker_state.settings.displayed_image.rsplit('_', 1)[-1])+1}"
# database.save_settings(worker_state.settings)
```

**The suggestion:** Commented-out code is noise. If you no longer need it, delete it — version control (git) preserves the history. If you're unsure whether you'll need it again, that's a sign a design decision wasn't finalized. Make the decision and commit to it.

---

### 4.4 The module and the main function share the same name

**Current code (from `main.py`):**
```python
from core import frame_worker
worker_task = asyncio.create_task(frame_worker.frame_worker(driver))
```

**The issue:** `frame_worker.frame_worker(driver)` reads as "the frame_worker function inside the frame_worker module." This kind of naming collision is disorienting, especially for someone new to the code.

**Suggestion:** Rename the function to `run_worker` or `start_worker` to distinguish it from the module name. This is a small change with a big readability payoff.

---

## 5. `drivers/`

The driver architecture is well thought out — using a mock driver for development is exactly the right pattern. Let's formalize it.

### 5.1 No formal interface contract (Abstract Base Class or Protocol)

**Current state:** `MockDriver` and `SPIDriver` are expected to have the same interface, but this is enforced only by convention. If you add a method to `SPIDriver` and forget to add it to `MockDriver`, you won't know until you run in mock mode and get an `AttributeError`.

**What to do instead — define a Protocol:**
```python
# drivers/display_interface.py (expand the existing file)
from typing import Protocol, runtime_checkable

@runtime_checkable
class DisplayDriver(Protocol):
    def display_init(self) -> None: ...
    def display_sleep(self) -> None: ...
    def show_image_data(self, image_data: bytes) -> None: ...
    async def show_image_data_async(self, image_data: bytes) -> None: ...
    async def wait_for_display_async(self) -> None: ...
```

Then type-hint `driver` as `DisplayDriver` everywhere. Your editor and type checker will warn you immediately if a driver is missing a required method.

---

### 5.2 Unused imports in `spi_driver.py`

**Current code:**
```python
import os
import random
```

**The issue:** `os` and `random` are only used in the `if __name__ == '__main__'` test block, not in any class methods. They pollute the module namespace when imported in production.

**Suggestion:** Move those imports inside the `if __name__ == '__main__'` block, or delete the block entirely. Keep the production module clean.

---

### 5.3 Blocking SPI calls inside an async method

**Current code:**
```python
async def show_image_data_async(self, image_data):
    self.write_cmd(CMD_DTM)       # blocking SPI write
    self.write_bytes(image_data)  # blocking SPI write — could be megabytes
    self.write_cmd(CMD_DRF)
    self.write_data(0x00)
    await asyncio.sleep(0.001)
    await self.wait_for_display_async()
```

**The issue:** `write_bytes` performs a synchronous/blocking SPI transfer that can take hundreds of milliseconds for a full frame. Calling this directly from an async method blocks the entire asyncio event loop for that duration — meaning FastAPI cannot process any incoming requests while the display is updating.

**The correct fix** is to run the blocking SPI operation in a thread pool so the event loop stays free:
```python
import asyncio

async def show_image_data_async(self, image_data: bytes) -> None:
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, self.show_image_data, image_data)
```

This is one of the most common asyncio mistakes, and understanding it is a significant step forward in building responsive async applications.

---

### 5.4 Hardware initialization in `__init__` with no error handling

**Current code:**
```python
def __init__(self):
    self.spi = busio.SPI(board.SCK, MOSI=board.MOSI)
    while not self.spi.try_lock():
        pass
    ...
    self.display_init()
```

**The issue:** `while not self.spi.try_lock(): pass` is a busy-wait spin loop — it burns CPU while waiting instead of sleeping. If the SPI bus is held for any reason, this will pin a CPU core. And if `display_init()` fails (hardware error, wrong wiring), the exception propagates out of startup and crashes the entire server with no graceful message.

**Suggestion:**
```python
import time

def __init__(self):
    self.spi = busio.SPI(board.SCK, MOSI=board.MOSI)
    for _ in range(100):  # max 1 second of trying
        if self.spi.try_lock():
            break
        time.sleep(0.01)
    else:
        raise RuntimeError("Could not acquire SPI bus lock")
    try:
        self.display_init()
    except Exception as e:
        raise RuntimeError(f"Display initialization failed: {e}") from e
```

---

## 6. `main.py`

The entry point is well-organized and readable. The section comments and lifespan management are great habits. Here's what to tighten up.

### 6.1 Mutable default argument in route handler

**Current code:**
```python
@app.post("/api/settings/update")
async def update_settings(settings: SettingsModel = database.get_settings()):
```

**The issue:** This is one of Python's classic gotchas. Default argument expressions are evaluated **once** when the function is defined, not on each call. This means the default `SettingsModel` is the one that existed at server startup — it never updates. Any client that calls this endpoint without a body gets the stale frozen default.

**What to do instead:**
```python
from typing import Optional

@app.post("/api/settings/update")
async def update_settings(settings: SettingsModel):
    ...
```

Make the body required. If you need a default, use `Depends()` with a callable that fetches fresh settings each time.

---

### 6.2 `GalleryCreate` model is defined but never used

**Current code:**
```python
class GalleryCreate(BaseModel):
    name: str
```

**The suggestion:** The `create_gallery` endpoint takes the name from the URL path (`gallery_name`), so this model was never wired up. Dead code like this distracts readers — delete it, and your intent becomes clearer.

---

### 6.3 HTTP verbs don't follow REST conventions

**Current code:**
```python
@app.post("/api/galleries/{gallery_name}/create")
@app.post("/api/galleries/{gallery_name}/delete")
@app.post("/api/galleries/{gallery_name}/rename")
```

**The issue:** REST conventions exist so that HTTP clients, proxies, caches, and developers can make reasonable assumptions about what an endpoint does. `POST /delete` is semantically confusing — it uses the verb for "creating a new resource" to perform a deletion.

**The idiomatic REST approach:**
| Action | Current | Better |
|--------|---------|--------|
| Create | `POST /galleries/{name}/create` | `POST /galleries` (body contains name) |
| Delete | `POST /galleries/{name}/delete` | `DELETE /galleries/{name}` |
| Rename | `POST /galleries/{name}/rename` | `PATCH /galleries/{name}` (body contains new_name) |

You don't have to follow REST perfectly, but at minimum stopping the use of `POST` for destructive operations prevents confusion. `DELETE` methods are also automatically excluded from browser prefetch and caching pipelines, which matters for safety.

---

### 6.4 Every endpoint pauses the worker — consider a proper lock instead

**Current pattern:**
```python
@app.get("/api/galleries")
async def get_galleries():
    try:
        await frame_worker.set_worker_state("PAUSED")
        galleries = database.get_all_galleries()
        return {"galleries": galleries}
    finally:
        await frame_worker.set_worker_state("RUNNING")
```

**The issue:** This pattern is repeated across every single handler. Beyond the repetition, it's a coarse hammer — you're stopping the entire display worker for operations that might not need it (like listing galleries or getting settings, which are read-only). It also means two simultaneous API requests can race to resume/pause the worker in unexpected ways.

**A cleaner approach** would be a shared `asyncio.Lock` for any operation that writes to the filesystem:
```python
# In database.py or a shared module
_db_lock = asyncio.Lock()

# In handlers that write data:
async with _db_lock:
    database.delete_gallery(gallery_name)
```

The worker would also acquire this lock before reading files. This is more precise and removes repetitive boilerplate from every handler.

---

### 6.5 SPA catch-all doesn't return `index.html` as fallback

**Current code:**
```python
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    file_path = os.path.join(build_dir, full_path)
    if os.path.exists(file_path) and full_path != "":
        return FileResponse(file_path)
    # If file doesn't exist, falls through with no return — FastAPI returns null body
```

**The issue:** When a user navigates directly to a React route like `/galleries/my-trip`, FastAPI receives this request, doesn't find a file at `frontend_build/galleries/my-trip`, and returns an implicit `None` — which FastAPI serializes as a `200 OK` with a `null` body. The browser gets nothing, and the SPA breaks.

**What to do instead:**
```python
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    file_path = os.path.join(build_dir, full_path)
    if full_path and os.path.exists(file_path):
        return FileResponse(file_path)
    # Fall back to index.html for all unknown routes (SPA client-side routing)
    return FileResponse(os.path.join(build_dir, "index.html"))
```

---

### 6.6 CORS misconfiguration: wildcard origin with credentials

**Current code:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    ...
)
```

**The issue:** The CORS specification explicitly forbids `allow_credentials=True` with `allow_origins=["*"]`. Modern browsers will reject these responses. If you need credentials, you must specify the exact allowed origins. If you're only running on a local network, this might not currently cause issues, but it's a configuration that will confuse you when things mysteriously fail.

**Fix for development:**
```python
allow_origins=["http://localhost:5173", "http://localhost:3000"],
allow_credentials=True,
```

**Fix for production:** replace with the actual Pi's local network address or hostname.

---

## 7. Whole Backend View

After reviewing every file, here are the broader themes and architectural observations. These are the lessons that cut across all the individual suggestions above.

---

### 7.1 Replace `print()` with proper logging

Every diagnostic message in the codebase uses `print()`. This has no timestamps, no severity levels, no way to filter by module, and no way to redirect output to a file without shell redirects.

Python's standard `logging` module costs almost nothing to adopt:
```python
import logging
logger = logging.getLogger(__name__)

# Then replace:
print("Worker cancelled, shutting down...")
# With:
logger.info("Worker cancelled, shutting down")
```

With a one-time setup in `main.py`:
```python
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
```

When you're SSH'd into your Pi at midnight debugging a display refresh issue, you will be very glad to have timestamps in your logs.

---

### 7.2 Hardware dependencies shouldn't be unconditional in `requirements.txt`

**Current `requirements.txt`:**
```
adafruit-blinka
RPi.GPIO
```

These packages will fail to install on any non-Raspberry Pi machine, including any CI system, Docker container, or developer laptop.

**The established pattern** is to split requirements:
- `requirements.txt` — common dependencies (FastAPI, Pillow, etc.)
- `requirements-pi.txt` — hardware-specific packages, installed only on the Pi

Or use an optional extras marker, or simply document in the README that hardware packages must be installed separately on Pi. This unlocks proper development workflows without a Pi in the loop.

---

### 7.3 `numpy` is missing from `requirements.txt`

`image_processor.py` imports and uses `numpy` (`import numpy as np`), but it's not listed in `requirements.txt`. This is a silent dependency — the project works if numpy happens to already be installed but will break on a fresh environment with a confusing `ModuleNotFoundError`.

Add it:
```
numpy
```

---

### 7.4 There are no tests

This is the elephant in the room. The pure logic functions — `_compute_next_index`, the dithering, the path resolution — are completely untested. It's understandable for a personal project to skip tests in early development, but the moment you have a bug in the image index logic or the metadata sync, you'll spend far more time debugging than writing a test suite would have cost.

**A gentle start:** pick the two or three functions with the most complex logic (the index computation in `frame_worker.py` and the sort key in `database.py` are good candidates) and write a handful of unit tests for them. You don't need 100% coverage. Just the habit of "I changed this function, let me run the tests" is transformative.

```
backend/
  tests/
    test_frame_worker.py
    test_database.py
```

---

### 7.5 Consider extracting display constants to a shared `config.py`

**Current state:** `DISPLAY_WIDTH = 800` and `DISPLAY_HEIGHT = 480` are defined in `spi_driver.py`, but `image_processor.py` needs them too — and currently hardcodes `(800, 480)` or `(480, 800)` directly.

This is a sign that these constants haven't found their right home yet. A small `backend/config.py` can hold all the hardware/environment constants:
```python
# config.py
DISPLAY_WIDTH: int = 800
DISPLAY_HEIGHT: int = 480
```

Both `spi_driver.py` and `image_processor.py` import from `config.py`. Change the display in the future? Update one file.

---

### 7.6 The file storage approach is fine — but protect it with atomic writes

You're using JSON files for persistence. For a personal photo frame with one user, this is a completely reasonable choice. Don't let anyone pressure you into reaching for a database before you need one.

What you *do* need — and what is covered in section 2.4 above — is **atomic file writes**. A Raspberry Pi can lose power at any time. Without atomic writes, a power cut during `save_json` corrupts your settings or metadata and the app won't start cleanly next time. This is the one resilience improvement that will save you from a real headache.

---

*That's the full review. The most impactful changes to make first, in order of priority: the path traversal fix (security), the atomic JSON writes (data integrity), the mutable default argument bug (correctness), and adding proper logging (debuggability). Everything else is a quality-of-life improvement that will make the codebase progressively easier to work with.*
