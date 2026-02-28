"""Display driver factory for e-ink frame."""
import os


def get_display_driver():
    """
    Factory function to get the appropriate display driver based on environment.
    
    Returns:
        SPIDriver if RUNNING_ON_PI is 'true', otherwise MockDriver
    """
    running_on_pi = os.getenv('RUNNING_ON_PI', 'false').lower() == 'true'
    
    if running_on_pi:
        from drivers.spi_driver import SPIDriver
        print("Initializing SPI Driver for Raspberry Pi...")
        return SPIDriver()
    else:
        from drivers.mock_driver import MockDriver
        print("Initializing Mock Driver for development...")
        return MockDriver()
