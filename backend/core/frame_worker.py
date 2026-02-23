import threading
import time
import json
from drivers.mock_display import MockDriver # Swap with RealDriver on Pi

# 1. Shared Synchronization Objects
# These allow the Boss and Assistant to talk without crashing
worker_condition = threading.Condition()
state = "RUNNING"  # Global state: "RUNNING" or "PAUSED"
seconds_remaining = 1800  # Default 30 mins

def frame_worker():
    global state, seconds_remaining
    
    # Initialize the hardware driver once
    driver = MockDriver() 
    
    print("Background Worker Started.")
    
    while True:
        with worker_condition:
            # --- THE TIMER LOGIC ---
            if seconds_remaining > 0:
                seconds_remaining -= 1
            
            # --- THE ACTION CHECK ---
            if seconds_remaining <= 0 and state == "RUNNING":
                print("Timer hit 0. Updating Frame...")
                
                # Try to find the next photo path from your JSON/Files
                next_photo = get_next_photo_path() 
                
                if next_photo:
                    # This is the 'heavy' SPI part (approx 30s)
                    driver.display(next_photo)
                
                # Reset timer from your settings.json
                seconds_remaining = load_timer_value()

        # Sleep for 1 second. This is 'efficient polling'.
        # The CPU stays idle for 99.9% of this second.
        time.sleep(1)

def load_timer_value():
    try:
        with open("data/settings.json", "r") as f:
            data = json.load(f)
            return data.get("timer_seconds", 1800)
    except:
        return 1800

def get_next_photo_path(): #TODO
    # Logic to look at metadata.json and find the next file
    # For now, just a placeholder
    return "data/photos/active/photo1.jpg"

# ... (Keep your existing variables and frame_worker function) ...

def set_worker_state(new_state: str): 
    """
    Safely updates the worker state and notifies the thread.
    new_state should be 'RUNNING' or 'PAUSED'
    """
    global state
    with worker_condition:
        state = new_state
        print(f"Worker state changed to: {state}")
        # We notify() so if the worker was waiting on a condition, it wakes up
        worker_condition.notify_all()

def force_refresh():
    """
    Forces the frame to update on the next tick by resetting timer to 0.
    """
    global seconds_remaining
    with worker_condition:
        seconds_remaining = 0
        worker_condition.notify_all()