# Hardware interfaces, passive radio discovery and shared UPS measurement validation.
"""TFT ST7789 backend and hardware-independent USB/power probes."""
from pathlib import Path
import time
import struct
import json
import math
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class UpsReading:
    voltage: float
    current_ma: float

    @property
    def capacity(self):
        # Voltage-only estimate, not a calibrated fuel gauge.
        return round(max(0, min(100, (self.voltage - 3.0) / 1.2 * 100)))

    @property
    def state(self):
        if self.current_ma > 20:
            return 'Charging'
        if self.current_ma < -20:
            return 'Discharging'
        return 'Idle'

    def lines(self):
        warning = ' LOW' if self.voltage <= 3.4 and self.current_ma < -20 else ''
        return (f'Battery: ~{self.capacity}%  {self.voltage:.2f}V{warning}',
                f'{self.state}  {self.current_ma:+.0f}mA')

def decode_ina219(bus_register, shunt_register):
    # INA219 bus register: 4mV/bit, bits 15:3; bit 0 flags math overflow.
    # Shunt voltage: signed 16-bit, 10uV/bit, across a 0.1 ohm resistor.
    if bus_register & 1:
        raise ValueError('INA219 overflow')
    voltage = (bus_register >> 3) * 0.004
    signed = shunt_register - 65536 if shunt_register & 0x8000 else shunt_register
    current_ma = signed * 0.1
    if not 2.5 <= voltage <= 4.35 or abs(current_ma) > 3200:
        raise ValueError('Implausible battery reading')
    return UpsReading(voltage, current_ma)

def waveshare_c_read(bus_factory=None):
    """Read only measurement registers; no INA219 configuration writes."""
    if bus_factory is None:
        from smbus import SMBus
        bus_factory = SMBus
    bus = bus_factory(1)
    try:
        def register(number):
            data = bus.read_i2c_block_data(0x43, number, 2)
            return (data[0] << 8) | data[1]
        return decode_ina219(register(0x02), register(0x01))
    finally:
        bus.close()

def ups_sample(config, reader=waveshare_c_read):
    """Read once; expose numerical telemetry and independently rendered labels."""
    if config.get('UPS_PROFILE') != 'waveshare-c':
        return (battery_status(), ''), None
    try:
        reading = reader()
        return reading.lines(), {
            'available': True, 'voltage': reading.voltage,
            'current_ma': reading.current_ma, 'percent': reading.capacity,
            'state': reading.state,
            'low': reading.voltage <= 3.4 and reading.current_ma < -20,
        }
    except (OSError, ValueError, ImportError, IndexError):
        return ('UPS: unavailable', 'Check I2C / battery'), None

def battery_snapshot(path, now):
    """Validate shared UPS telemetry, with one transitional legacy decoder."""
    unavailable = {'available': False, 'state': 'Telemetry unavailable or stale'}
    try:
        data = json.loads(Path(path).read_text())
        stamp = data['monotonic']
        if type(stamp) not in (int, float) or not 0 <= now - stamp <= 45:
            return unavailable
        reading = data.get('reading')
        if 'reading' in data:
            if not isinstance(reading, dict):
                return unavailable
            v, a, p = (reading[k] for k in ('voltage', 'current_ma', 'percent'))
            if not all(type(x) in (int, float) and math.isfinite(x) for x in (v, a, p)):
                return unavailable
            if not (2.5 <= v <= 4.35 and abs(a) <= 3200 and 0 <= p <= 100):
                return unavailable
            if reading.get('state') not in ('Charging', 'Discharging', 'Idle'):
                return unavailable
            return {**reading, 'available': True, 'age': round(now - stamp)}
        # Only old controller publications need this compatibility path.
        lines = data.get('lines', [])
        v = re.search(r'~(\d+)%\s+([\d.]+)V', lines[0])
        a = re.search(r'(Charging|Discharging|Idle)\s+([+-]?\d+)mA', lines[1])
        if not v or not a:
            return unavailable
        return {'available': True, 'percent': int(v[1]), 'voltage': float(v[2]),
                'state': a[1], 'current_ma': int(a[2]), 'low': ' LOW' in lines[0],
                'age': round(now - stamp)}
    except (OSError, ValueError, TypeError, KeyError, IndexError):
        return unavailable

def ups_lines(config, reader=waveshare_c_read):
    if config.get('UPS_PROFILE') != 'waveshare-c':
        return (battery_status(), '')
    try:
        return reader().lines()
    except (OSError, ValueError, ImportError, IndexError):
        return ('UPS: unavailable', 'Check I2C / battery')

def radio_ports(dev=Path('/dev'), match=''):
    """USB serial candidates, not proof of CAT or audio capability."""
    stable = {}
    for link in sorted((dev / 'serial/by-id').glob('*')):
        try:
            stable[link.resolve(strict=True).name] = link.name
        except OSError:
            continue
    ports = []
    for pattern in ('ttyACM*', 'ttyUSB*'):
        for port in sorted(dev.glob(pattern)):
            name = stable.get(port.name, port.name)
            if not match or match.casefold() in name.casefold() or match.casefold() in port.name.casefold():
                ports.append((name, port.name))
    return tuple(sorted(ports))

def battery_status(root=Path('/sys/class/power_supply')):
    """Only report battery data exposed by Linux; never guess a percentage."""
    for supply in sorted(root.glob('*')):
        try:
            if (supply / 'type').read_text().strip() != 'Battery':
                continue
            capacity = int((supply / 'capacity').read_text().strip())
            if not 0 <= capacity <= 100:
                continue
            try:
                status = (supply / 'status').read_text().strip()
            except OSError:
                status = ''
            return f'Battery: {capacity}% {status}'.strip()
        except (OSError, ValueError):
            continue
    return 'Battery: unavailable'

def rgb565(image):
    data = bytearray()
    for r, g, b in image.convert('RGB').getdata():
        value = ((r & 248) << 8) | ((g & 252) << 3) | (b >> 3)
        data.extend((value >> 8, value & 255))
    return data

class TftDisplay:
    """Mini PiTFT 240x240: SPI0 CE0, DC25, backlight22, no GPIO reset."""
    def __init__(self, config):
        import spidev
        import gpiod
        from gpiod.line import Direction, Value
        self.Value = Value
        self.rotation = int(config.get('TFT_ROTATION', '180'))
        self.offset = int(config.get('TFT_Y_OFFSET', '80'))
        self.dc, self.bl = 25, 22
        self.spi = spidev.SpiDev()
        self.io = None
        try:
            self.spi.open(0, 0)
            self.spi.mode = 0
            self.spi.max_speed_hz = 16000000  # conservative margin during commissioning
            self.io = gpiod.request_lines(config.get('GPIO_CHIP', '/dev/gpiochip0'),
                consumer='qft8-tft',
                config={p: gpiod.LineSettings(direction=Direction.OUTPUT,
                    output_value=Value.INACTIVE) for p in (self.dc, self.bl)})
            self.command(0x01)  # software reset; GPIO24 is a button
            time.sleep(0.15)
            self.command(0x11)
            time.sleep(0.12)
            self.command(0x3A, b'\x55')  # 16-bit colour
            # Match the Mini PiTFT reference driver: MX+MY with RGB order.
            # Its 240-row viewport begins at RAM row 80 in this mode.
            self.command(0x36, b'\xc0')
            self.command(0x21)  # IPS inversion
            self.command(0x13)
            self.command(0x29)
            time.sleep(0.1)
        except Exception:
            self.cleanup()
            raise

    def command(self, cmd, data=b''):
        self.io.set_value(self.dc, self.Value.INACTIVE)
        self.spi.writebytes([cmd])
        if data:
            self.io.set_value(self.dc, self.Value.ACTIVE)
            self.spi.writebytes2(data)

    def contrast(self, level):
        # Mini PiTFT backlight is binary; dim means off, not software PWM.
        self.io.set_value(self.bl, self.Value.ACTIVE if level else self.Value.INACTIVE)

    def display(self, image):
        image = image.rotate(self.rotation)
        self.command(0x2A, struct.pack('>HH', 0, 239))
        self.command(0x2B, struct.pack('>HH', self.offset, self.offset + 239))
        self.command(0x2C, rgb565(image))

    def cleanup(self):
        try:
            if self.io is not None:
                self.io.release()
                self.io = None
        finally:
            self.spi.close()

# HADARS brand colours; dark text on orange and light blue-grey maximises contrast.
HADARS_ORANGE = '#E67202'
HADARS_BLUE_GREY = '#D5E0EB'
HADARS_CHARCOAL = '#1F1F1F'
HADARS_BLUE = '#005BB8'
STATUS_OK = '#126333'
STATUS_WARN = '#A32B13'

def colour_frame(heading, lines, battery=('Battery: unavailable', '')):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new('RGB', (240, 240), HADARS_BLUE_GREY)
    draw = ImageDraw.Draw(image)
    path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    def label(x, y, value, size, colour, fontpath=path):
        value = str(value)
        font = ImageFont.truetype(fontpath, size)
        while size > 10 and draw.textlength(value, font=font) > 220:
            size -= 1
            font = ImageFont.truetype(fontpath, size)
        while value and draw.textlength(value, font=font) > 220:
            value = value[:-1]
        draw.text((x, y), value, font=font, fill=colour)
    draw.rectangle((0, 0, 239, 38), fill=HADARS_ORANGE)
    label(10, 10, heading, 17, HADARS_CHARCOAL, bold)
    # Optional QR library: encode the portal URL only, never credentials.
    if heading == 'CONNECT TO STATION' and len(lines)>1:
        try:
            import ipaddress, qrcode
            address=str(ipaddress.IPv4Address(lines[1]))
            qr=qrcode.QRCode(box_size=4,border=4)
            qr.add_data('http://'+address+':8080/');qr.make(fit=True)
            code=qr.make_image(fill_color='black',back_color='white').convert('RGB')
            if code.width<=200 and code.height<=164:
                image.paste(code,((240-code.width)//2,40))
                label(10,217,address+':8080',13,HADARS_CHARCOAL,bold)
                return image
        except (ImportError,ValueError):pass
    for i, line in enumerate(lines[:4]):
        y = 46 + 33 * i
        value = str(line)
        colour = HADARS_CHARCOAL
        fontpath = path
        if any(term in value for term in ('STOPPED', 'not detected', 'OFFLINE', 'RECOVERY MODE', 'failed')):
            colour, fontpath = STATUS_WARN, bold
        elif value.startswith(('Bridge: running', 'Radio: detected')):
            colour, fontpath = STATUS_OK, bold
        elif 'HOME NETWORK' in value or 'PORTABLE HOTSPOT' in value:
            colour, fontpath = HADARS_BLUE, bold
        label(10, y, value, 17, colour, fontpath)
        draw.line((10, y+26, 230, y+26), fill='#AAB9C7')
    if isinstance(battery, str):
        battery = (battery, '')
    draw.rectangle((0, 174, 239, 210), fill=HADARS_CHARCOAL)
    label(10, 176, battery[0], 14, '#FFBC72' if ' LOW' in battery[0] else '#FFFFFF', bold)
    label(10, 193, battery[1], 12, '#D5E0EB')
    draw.rectangle((0, 211, 239, 239), fill=HADARS_ORANGE)
    label(10, 217, 'A: Page/WLAN  B: Off', 13, HADARS_CHARCOAL, bold)
    return image
