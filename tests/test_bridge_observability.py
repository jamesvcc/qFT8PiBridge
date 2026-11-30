from unittest.mock import patch
import health
with patch.object(health,'cmd',side_effect=['password: secret\nclient connected: qFT8 (address)\nFAIL-SAFE (nothing from client)\nsession of qFT8 ended: reason','ESTAB 0 0 local peer']):
    result=health.bridge_summary()
assert result['connections']==1 and result['failsafes']==1 and result['session_ends']==1 and result['tcp_sessions']==1
assert 'secret' not in str(result) and 'address' not in str(result)
with patch.object(health,'cmd',return_value=None):
    result=health.bridge_summary()
assert result['connections'] is None and result['tcp_sessions'] is None
print('PASS: bounded bridge counters and unavailable state')
