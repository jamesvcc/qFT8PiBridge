"""Offline regression checks for idle scheduling and viewer leases."""
from unittest.mock import patch
from qft8_pages import ButtonMonitor
import status

buttons = ButtonMonitor(lambda: False, lambda: False)
buttons.events.put('page')
buttons.events.put('shutdown')
assert buttons.pending(timeout=1) == ['page', 'shutdown']
assert buttons.pending(timeout=.001) == []

sampler = status.Sampler()
assert sampler.interval(100) == status.IDLE_INTERVAL
with patch.object(status.time, 'monotonic', return_value=100):
    assert sampler.snapshot() is None
assert sampler.wake.is_set()
assert sampler.interval(101) == status.INTERVAL
assert sampler.interval(121) == status.IDLE_INTERVAL
sampler.wake.clear()
with patch.object(status.time, 'monotonic', return_value=122):
    sampler.latest = (120, {'interval': 60})
    assert sampler.snapshot()['age_seconds'] == 2
assert sampler.wake.is_set()
print('PASS: queued button wakeups and adaptive telemetry lease')
