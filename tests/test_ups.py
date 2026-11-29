# Exercise reference UPS measurements and battery interpretation.
from qft8_hardware import decode_ina219, waveshare_c_read, ups_lines, UpsReading
from unittest.mock import Mock

# 3.8 V, -250 mA and +125 mA (0.1 mA per shunt register LSB).
busreg = (950 << 3) | 2
r = decode_ina219(busreg, (-2500) & 0xffff)
assert abs(r.voltage - 3.8) < 1e-9
assert r.current_ma == -250 and r.state == 'Discharging' and r.capacity == 67
assert decode_ina219(busreg, 1250).state == 'Charging'
assert decode_ina219(busreg, 0).state == 'Idle'
assert UpsReading(3.4, -100).lines()[0].endswith('LOW')
assert not UpsReading(3.4, 100).lines()[0].endswith('LOW')
assert UpsReading(4.25, 0).capacity == 100
for raw in (busreg | 1, 0, 65528):
    try:
        decode_ina219(raw, 0)
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid reading accepted')
bus = Mock()
bus.read_i2c_block_data.side_effect = [[busreg >> 8, busreg & 255], [0xf6, 0x3c]]
factory = Mock(return_value=bus)
assert waveshare_c_read(factory) == r
factory.assert_called_once_with(1)
assert [c.args for c in bus.read_i2c_block_data.call_args_list] == [(0x43, 2, 2), (0x43, 1, 2)]
bus.close.assert_called_once()
assert not bus.write_i2c_block_data.called
assert ups_lines({'UPS_PROFILE': 'waveshare-c'}, Mock(side_effect=OSError))[0] == 'UPS: unavailable'
print('PASS: INA219 conversion, signed current, read-only bus access, invalid readings and low warning.')
