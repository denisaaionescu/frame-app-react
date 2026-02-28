"""Mock display driver for development/testing - mirrors SPIDriver interface."""
import asyncio


class MockDriver:
    """Mock display driver with same interface as SPIDriver but does nothing."""
    
    def __init__(self):
        print("MockDriver initialized (no-op)")
    
    def wait_for_display(self):
        """Mock wait - does nothing"""
        pass
    
    async def wait_for_display_async(self):
        """Mock async wait - yields control briefly"""
        await asyncio.sleep(0.001)
    
    def write_cmd(self, command):
        """Mock write command - does nothing"""
        pass
    
    def write_data(self, data):
        """Mock write data - does nothing"""
        pass
    
    def display_init(self):
        """Mock display init - does nothing"""
        print("MockDriver: display_init called (no-op)")
    
    def acep_color(self, color):
        """Mock color display - does nothing"""
        print(f"MockDriver: acep_color({color}) called (no-op)")
    
    def display_sleep(self):
        """Mock display sleep - does nothing"""
        print("MockDriver: display_sleep called (no-op)")
    
    def load_image_data(self, path):
        """Mock load image - returns empty bytes"""
        print(f"MockDriver: load_image_data({path}) called (no-op)")
        return b''
    
    def write_bytes(self, bytes_data):
        """Mock write bytes - does nothing"""
        pass
    
    def show_image_data(self, image_data):
        """Mock show image - does nothing"""
        print(f"MockDriver: show_image_data called with {len(image_data)} bytes (no-op)")
    
    async def show_image_data_async(self, image_data):
        """Mock async show image - does nothing"""
        print(f"MockDriver: show_image_data_async called with {len(image_data)} bytes (no-op)")
        await asyncio.sleep(0.001)