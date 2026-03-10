"""
Frame worker module - manages periodic display updates in the background.
Uses asyncio for non-blocking operation alongside FastAPI.
"""
import asyncio
from pathlib import Path
from core import database, image_processor

class WorkerState:
    """Async-safe state management for the frame worker."""
    
    def __init__(self):
        self.running = True
        self.seconds_remaining = 1800
        self.lock = asyncio.Lock()
        self.refresh_event = asyncio.Event()
        self.settings = database.get_settings()  # Load initial settings
    
    async def is_running(self) -> bool:
        """Check if worker is in RUNNING state."""
        async with self.lock:
            return self.running
    
    async def set_running(self, value: bool) -> None:
        """Set worker running state."""
        async with self.lock:
            self.running = value
    
    async def get_time(self) -> int:
        """Get current seconds remaining."""
        async with self.lock:
            return self.seconds_remaining
    
    async def tick(self) -> int:
        """Decrement timer by 1 second and return new value."""
        async with self.lock:
            if self.seconds_remaining > 0:
                self.seconds_remaining -= 1
                # print(f"Timer tick: {self.seconds_remaining} seconds remaining")
            return self.seconds_remaining
    
    async def reset_timer(self, seconds: int) -> None:
        """Reset timer to specified number of seconds."""
        async with self.lock:
            self.seconds_remaining = seconds
    
    async def force_refresh(self) -> None:
        """Trigger immediate frame refresh."""
        self.refresh_event.set()


# Global worker state instance
worker_state = WorkerState()

async def get_next_photo() -> bytes:
    """
    Get the next photo to display, navigating by list-index so gaps from
    deletions never cause a crash.
    """
    previous_settings = worker_state.settings
    worker_state.settings = database.get_settings()

    if (previous_settings.displayed_style != worker_state.settings.displayed_style
            and worker_state.settings.displayed_style != "binary"):
        image_processor.create_binary_style(
            worker_state.settings.displayed_gallery,
            worker_state.settings.displayed_style,
        )

    photos = database.list_photos_in_gallery(
        worker_state.settings.displayed_gallery,
        worker_state.settings.displayed_style,
    )
    if not photos:
        raise FileNotFoundError("No photos available in gallery")

    # Find where we are in the sorted list; None if the photo was deleted
    current_stem = worker_state.settings.displayed_image
    current_index = next(
        (i for i, p in enumerate(photos) if Path(p.filename).stem == current_stem),
        None,
    )

    if worker_state.settings.display_continuous_image and current_index is not None:
        next_index = current_index
    else:
        next_index = (current_index + 1) % len(photos) if current_index is not None else 0

    next_photo_meta = photos[next_index]
    next_stem = Path(next_photo_meta.filename).stem
    original_photo_filename = next_photo_meta.filename
    next_photo_filename = next_stem + ".bin"

    worker_state.settings.displayed_image = next_stem
    database.save_settings(worker_state.settings)

    image_path = database.get_photo_path(
        worker_state.settings.displayed_gallery, "binary", next_photo_filename
    )
    original_path = database.get_photo_path(
        worker_state.settings.displayed_gallery,
        style=worker_state.settings.displayed_style,
        filename=original_photo_filename,
    )

    if not image_path.exists() and original_path.exists():
        try:
            image_processor.create_binary_photo(
                worker_state.settings.displayed_gallery,
                worker_state.settings.displayed_style,
                original_photo_filename,
            )
        except Exception as e:
            print(f"Error creating binary photo: {e}")
            raise

    print(f"Attempting to load image: {image_path}")
    try:
        with open(image_path, "rb") as f:
            image_bytes = f.read()
        print(f"Image loaded successfully: {image_path}")
    except FileNotFoundError:
        print(f"Image file not found: {image_path}")
        raise
    except Exception as e:
        print(f"Error loading image: {e}")
        raise

    return image_bytes


async def wait_for_gallery() -> bool:
    """
    Wait until a valid gallery with images is available.
    Returns True when a gallery is found.
    """
    while True:
        worker_state.settings = database.get_settings()
        galleries = database.get_all_galleries()

        if galleries:
            # Pick configured gallery if valid, otherwise first available
            if worker_state.settings.displayed_gallery in galleries:
                gallery = worker_state.settings.displayed_gallery
            else:
                gallery = galleries[0]
                worker_state.settings.displayed_gallery = gallery
                database.save_settings(worker_state.settings)

            # Check if the gallery actually has images
            try:
                photos = database.list_photos_in_gallery(gallery, worker_state.settings.displayed_style)
                if photos:
                    print(f"Gallery '{gallery}' ready with {len(photos)} photo(s)")
                    return True
            except Exception:
                pass

        print("No gallery with images found, retrying in 10 seconds...")
        await asyncio.sleep(10)


async def frame_worker(driver):
    """
    Background worker that updates the display on a timer.
    """
    print("Background Worker Started")

    # Wait until a valid gallery with images exists
    await wait_for_gallery()

    # Load initial timer value
    timer_value = worker_state.settings.timer_seconds
    await worker_state.reset_timer(timer_value)
    print(f"Timer set to {timer_value} seconds")

    while True:
        try:
            if not worker_state.settings.display_continuous_image:
                remaining = await worker_state.tick()
            is_running = await worker_state.is_running()
            force_refresh = worker_state.refresh_event.is_set()
            previous_timer_setting = worker_state.settings.timer_seconds
            worker_state.settings = database.get_settings()  # Refresh settings to catch any changes

            if previous_timer_setting != worker_state.settings.timer_seconds:
                print(f"Timer setting changed from {previous_timer_setting} to {worker_state.settings.timer_seconds} seconds - resetting timer")
                await worker_state.reset_timer(worker_state.settings.timer_seconds)

            if (remaining <= 0 or force_refresh) and is_running:
                print("Timer expired - Updating Frame...")

                if force_refresh:
                    worker_state.refresh_event.clear()
                    print("Force refresh triggered")

                try:
                    next_photo = await get_next_photo()

                    if next_photo:
                        print("Displaying image...")
                        await driver.show_image_data_async(next_photo)
                        # worker_state.settings.displayed_image = f"img_{int(worker_state.settings.displayed_image.rsplit('_', 1)[-1])+1}"
                        # database.save_settings(worker_state.settings)
                        print("Frame updated successfully")

                except FileNotFoundError as e:
                    print(f"Image file not found: {e} — waiting for gallery...")
                    await wait_for_gallery()  # Re-wait if gallery disappears
                except Exception as e:
                    print(f"Error updating frame: {e}")

                timer_value = worker_state.settings.timer_seconds
                await worker_state.reset_timer(timer_value)
                print(f"Timer reset to {timer_value} seconds")

            await asyncio.sleep(1)

        except asyncio.CancelledError:
            print("Worker cancelled, shutting down...")
            raise
        except Exception as e:
            print(f"Unexpected error in frame worker: {e}")
            await asyncio.sleep(1)


async def set_worker_state(new_state: str) -> None:
    """
    Set worker state to 'RUNNING' or 'PAUSED'.
    
    Args:
        new_state: Either 'RUNNING' or 'PAUSED'
    """
    running = new_state == "RUNNING"
    await worker_state.set_running(running)
    print(f"Worker state changed to: {new_state}")


async def force_refresh() -> None:
    """Trigger immediate frame refresh on next tick."""
    await worker_state.force_refresh()
    print("Force refresh triggered")


async def get_worker_status() -> dict:
    """
    Get current worker status.
    
    Returns:
        dict: Status information including running state and time remaining
    """
    return {
        "running": await worker_state.is_running(),
        "seconds_remaining": await worker_state.get_time()
    }
