import os
import random
import time
import asyncio
import busio
import board
import digitalio


# Display dimensions for GDEP073E01 Spectra E6
DISPLAY_WIDTH = 800     # pixels (0x320)
DISPLAY_HEIGHT = 480    # pixels (0x1E0)

# Display command constants
CMD_INIT = 0xAA         # Initialization command
CMD_PSR = 0x00          # Panel Setting Register
CMD_PWRR = 0x01         # Power Setting
CMD_SLEEP = 0x02        # Deep Sleep
CMD_POFS = 0x03         # Power Off Sequence
CMD_PON = 0x04          # Power On
CMD_BTST1 = 0x05        # Booster Soft Start 1
CMD_BTST2 = 0x06        # Booster Soft Start 2
CMD_BTST3 = 0x08        # Booster Soft Start 3
CMD_DTM = 0x10          # Data Transfer Mode
CMD_DRF = 0x12          # Display Refresh
CMD_IPC = 0x13          # Image Process Command
CMD_PLL = 0x30          # PLL Control
CMD_TSE = 0x41          # Temperature Sensor Enable
CMD_CDI = 0x50          # VCOM and Data Interval
CMD_TCON = 0x60         # TCON Setting
CMD_TRES = 0x61         # Resolution Setting
CMD_VDCS = 0x82         # VCOM DC Setting
CMD_T_VDCS = 0x84       # VCOM and Data Interval
CMD_AGID = 0x86         # Analog Gain ID
CMD_CCSET = 0xE0        # Cascade Setting
CMD_PWS = 0xE3          # Power Saving
CMD_TSSET = 0xE6        # Temperature Sensor Setting

class SPIDriver:
    """Driver for GDEP073E01 Spectra E6 e-ink display over SPI"""

    def __init__(self):
        # Initialize SPI (MISO not needed for this display)
        self.spi = busio.SPI(board.SCK, MOSI=board.MOSI)
        while not self.spi.try_lock():
            pass
        self.spi.configure(baudrate=1000000)

        # Setup the pins
        self.pin_dc = digitalio.DigitalInOut(board.D25)  # GPIO 25, Physical Pin 22
        self.pin_dc.direction = digitalio.Direction.OUTPUT
        self.pin_res = digitalio.DigitalInOut(board.D6)  # GPIO 6, Physical Pin 31
        self.pin_res.direction = digitalio.Direction.OUTPUT
        self.pin_cs = digitalio.DigitalInOut(board.D8)  # GPIO 8 (CE0), Physical Pin 24
        self.pin_cs.direction = digitalio.Direction.OUTPUT
        self.pin_busy = digitalio.DigitalInOut(board.D5)
        self.pin_busy.direction = digitalio.Direction.INPUT

        # Hardware reset sequence
        self.pin_res.value = False
        time.sleep(0.01)
        self.pin_res.value = True
        time.sleep(0.01)
        self.display_init()


    def wait_for_display(self):
        """ Wait till the display is ready """
        while not self.pin_busy.value:
            pass

    async def wait_for_display_async(self):
        """ Async version: Wait till the display is ready without blocking """
        while not self.pin_busy.value:
            await asyncio.sleep(0.01)

    def write_cmd(self, command):
        """ Send command to the display """
        self.pin_dc.value = False
        self.spi.write(bytes([command]))


    def write_data(self, data):
        """ Send data to the display """
        self.pin_dc.value = True
        data = data if isinstance(data, list) else [data]
        self.spi.write(bytes(data))


    def display_init(self):
        """
        Full display initialization sequence as provided by the manufacturer.
        https://www.good-display.com/product/442.html (under "Download" in Sample codes)
        """
        self.write_cmd(CMD_INIT)
        self.write_data([0x49, 0x55, 0x20, 0x08, 0x09, 0x18])
        self.write_cmd(CMD_PWRR)
        self.write_data([0x3F, 0x00, 0x32, 0x2A, 0x0E, 0x2A])
        self.write_cmd(CMD_PSR)
        self.write_data([0x5F, 0x69])
        self.write_cmd(CMD_POFS)
        self.write_data([0x00, 0x54, 0x00, 0x44])
        self.write_cmd(CMD_BTST1)
        self.write_data([0x40, 0x1F, 0x1F, 0x2C])
        self.write_cmd(CMD_BTST2)
        self.write_data([0x6F, 0x1F, 0x16, 0x25])
        self.write_cmd(CMD_BTST3)
        self.write_data([0x6F, 0x1F, 0x1F, 0x22])
        self.write_cmd(CMD_IPC)
        self.write_data([0x00, 0x04])
        self.write_cmd(CMD_PLL)
        self.write_data(0x02)
        self.write_cmd(CMD_TSE)
        self.write_data(0x00)
        self.write_cmd(CMD_CDI)
        self.write_data(0x3F)
        self.write_cmd(CMD_TCON)
        self.write_data([0x02, 0x00])
        self.write_cmd(CMD_TRES)
        self.write_data([0x03, 0x20, 0x01, 0xE0])
        self.write_cmd(CMD_VDCS)
        self.write_data(0x1E)
        self.write_cmd(CMD_T_VDCS)
        self.write_data(0x01)
        self.write_cmd(CMD_AGID)
        self.write_data(0x00)
        self.write_cmd(CMD_PWS)
        self.write_data(0x2F)
        self.write_cmd(CMD_CCSET)
        self.write_data(0x00)
        self.write_cmd(CMD_TSSET)
        self.write_data(0x00)
        self.write_cmd(CMD_PON)
        time.sleep(0.1)
        self.wait_for_display()


    def acep_color(self, color):
        """ Display a single 8-bit color on the display """
        self.write_cmd(CMD_DTM)
        for _ in range(DISPLAY_HEIGHT):
            for _ in range(DISPLAY_WIDTH // 2):  # 2 pixels per byte (4-bit mode)
                self.write_data(color)
        self.write_cmd(CMD_DRF)
        self.write_data(0x00)
        time.sleep(0.001)
        self.wait_for_display()


    def display_sleep(self):
        """ Put the display to sleep """
        self.write_cmd(CMD_SLEEP)
        self.write_data(0x00)
        self.wait_for_display()


    def load_image_data(self, path):
        """ Load image data from a file """
        with open(path, 'rb') as f:
            image_data = f.read()
        return image_data


    def write_bytes(self, bytes_data):
        """ Send bytes to the display """
        self.pin_dc.value = True
        self.spi.write(bytes_data)


    def show_image_data(self, image_data):
        """ Display the image data on the display """
        self.write_cmd(CMD_DTM)
        self.write_bytes(image_data)
        self.write_cmd(CMD_DRF)
        self.write_data(0x00)
        time.sleep(0.001)
        self.wait_for_display()


    async def show_image_data_async(self, image_data):
        """ Async display update - won't block your framework thread """
        self.write_cmd(CMD_DTM)
        self.write_bytes(image_data)
        self.write_cmd(CMD_DRF)
        self.write_data(0x00)
        await asyncio.sleep(0.001)
        await self.wait_for_display_async()  # ← Non-blocking wait


if __name__ == '__main__':

    folder = './backend/photos/poze_pi/binary'
    files = os.listdir(folder)
    file = random.choice(files)

    # Display is automatically initialized in __init__
    display = SPIDriver()
    image_data = display.load_image_data(f'{folder}/{file}')

    display.show_image_data(image_data)
    display.display_sleep()