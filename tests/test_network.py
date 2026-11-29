# Exercise home-network and hotspot decisions with controlled inputs.
from unittest.mock import Mock
from qft8_network import select_network, needs_hotspot, CLIENT, AP
import subprocess

# Home Wi-Fi succeeds: never activate the hotspot.
status = Mock(side_effect=[('', []), (CLIENT, ['192.168.1.42/24'])])
activate = Mock(return_value=True)
assert select_network(activate, status, 20) == CLIENT
activate.assert_called_once_with(CLIENT, 20)

# Unavailable or incorrect home credentials: one bounded attempt then AP.
status = Mock(side_effect=[('', []), ('', []), (AP, ['192.168.50.1/24'])])
activate = Mock(side_effect=[False, True])
assert select_network(activate, status, 20) == AP
assert [call.args for call in activate.call_args_list] == [(CLIENT, 20), (AP, 30)]

# An activated client without an IPv4 address is not considered usable.
status = Mock(side_effect=[('', []), (CLIENT, []), (CLIENT, []), (AP, ['192.168.50.1/24'])])
activate = Mock(return_value=True)
assert select_network(activate, status, 20) == AP

# A timeout still attempts the hotspot.
status = Mock(side_effect=[('', []), ('', []), (AP, ['192.168.50.1/24'])])
activate = Mock(side_effect=[subprocess.TimeoutExpired('nmcli', 20), True])
assert select_network(activate, status, 20) == AP

# Recovery does not scan or switch away from a working connection.
assert not needs_hotspot((CLIENT, ['192.168.1.42/24']))
assert not needs_hotspot((AP, ['192.168.50.1/24']))
assert needs_hotspot((CLIENT, []))
assert needs_hotspot(('', []))
assert needs_hotspot((AP, []))

# Both attempts fail: controller recovery remains possible.
assert select_network(Mock(return_value=False), Mock(return_value=('', [])), 20) is None
print('PASS: home-first, IPv4 check, timeout, hotspot fallback and stable-session policy.')

# Adopt a working OS profile instead of creating a duplicate.
home = 'netplan-wlan0-Home'
activate = Mock()
assert select_network(activate, Mock(return_value=(home, ['10.0.0.155/24'])), 45, client=home) == home
activate.assert_not_called()
assert not needs_hotspot((home, ['10.0.0.155/24']))
assert not needs_hotspot(('another-working-profile', ['10.0.0.2/24']))
assert needs_hotspot(('--', []))
