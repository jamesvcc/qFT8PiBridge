#!/usr/bin/python3
"""Best-effort SH1106 boot message; never require a display to boot the Pi."""
import logging
import time
from pathlib import Path
logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
log = logging.getLogger('qft8-oled-boot')

# Read the installed version for the yellow OLED heading; show ? if the file cannot be read.
def bridge_heading():
    try:
        with open('/opt/qft8/VERSION', encoding='ascii') as stream:
            version = stream.read(64).strip()
        if not version or not all((part.isdecimal() for part in version.split('.'))):
            raise ValueError('Invalid installed version')
    except (OSError, UnicodeError, ValueError):
        # Keep the display usable if version metadata is missing.
        version = '?'
    return 'qFT8 BRIDGE v' + version

# Wait briefly for I2C, draw the boot message, and leave the pixels visible for the controller.
def main():
    try:
        with open('/etc/qft8/controller.conf', encoding='utf-8') as stream:
            config = dict((line.strip().split('=',
                1) for line in stream if line.strip() and (not line.lstrip().startswith('#'))))
        if config.get('HARDWARE_PROFILE') == 'tft':
            # The controller owns the TFT for the entire running session.
            return
        bus = int(config.get('OLED_I2C_BUS', '1'))
        address = int(config.get('OLED_I2C_ADDRESS', '0x3C'), 0)
        # Device nodes can appear shortly after the modules-load service completes.
        deadline = time.monotonic() + 3.0
        while not Path(f'/dev/i2c-{bus}').exists():
            if time.monotonic() >= deadline:
                log.warning('I2C bus unavailable; skipping boot splash')
                return
            time.sleep(0.1)
        from luma.core.interface.serial import i2c
        from luma.oled.device import sh1106
        from PIL import Image, ImageDraw, ImageFont
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 9)
        serial = i2c(port=bus, address=address)
        try:
            device = sh1106(serial, width=128, height=64, rotate=0)
            # Luma normally blanks the display at process exit. Keep this frame
            # until the status controller initializes the screen and replaces it.
            device.persist = True
            device.contrast(int(config.get('OLED_CONTRAST', '96')))
            image = Image.new('1', (128, 64))
            for y, height, text in ((0,
                16,
                bridge_heading()),
                (16,
                12,
                'Booting Raspberry Pi'),
                (28,
                12,
                'Please wait...')):
                band = Image.new('1', (128, height))
                ImageDraw.Draw(band).text((0, 0), text, font=font, fill=1)
                image.paste(band, (0, y))
            device.display(image)
            log.info('Boot splash displayed; handing OLED to status controller')
        finally:
            serial.cleanup()
    except Exception as exc:
        log.warning('Boot splash skipped: %s', exc)
if __name__ == '__main__':
    main()
