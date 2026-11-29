# Exercise hardware helper behaviour without attaching devices.
from pathlib import Path
from tempfile import TemporaryDirectory
from qft8_hardware import radio_ports, battery_status, rgb565, colour_frame
from PIL import Image

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    assert radio_ports(root) == ()
    (root / 'ttyACM0').touch()
    (root / 'ttyUSB0').touch()
    byid = root / 'serial/by-id'
    byid.mkdir(parents=True)
    (byid / 'usb-QRP_Labs_QMX').symlink_to(root / 'ttyACM0')
    assert radio_ports(root, 'QMX') == (('usb-QRP_Labs_QMX', 'ttyACM0'),)
    assert len(radio_ports(root)) == 2
    assert battery_status(root) == 'Battery: unavailable'
    battery = root / 'BAT0'
    battery.mkdir()
    (battery / 'type').write_text('Battery')
    (battery / 'capacity').write_text('73')
    (battery / 'status').write_text('Charging')
    assert battery_status(root) == 'Battery: 73% Charging'
    (battery / 'capacity').write_text('101')
    assert battery_status(root) == 'Battery: unavailable'

image = Image.new('RGB', (3, 1))
image.putdata([(255, 0, 0), (0, 255, 0), (0, 0, 255)])
assert rgb565(image) == bytes.fromhex('f80007e0001f')
frame = colour_frame('qFT8 Bridge v1.0', ['Bridge: running', 'Radio: detected', 'WLAN: AP', '192.168.50.1'])
assert frame.size == (240, 240) and frame.mode == 'RGB'
print('PASS: USB candidates, battery reporting, RGB565 and colour layout.')

# Brand palette and high-contrast display regions.
assert frame.getpixel((0, 0)) == (230, 114, 2)
assert frame.getpixel((0, 40)) == (213, 224, 235)
assert frame.getpixel((0, 175)) == (31, 31, 31)
assert frame.getpixel((0, 239)) == (230, 114, 2)
