# Validate timing payloads before privileged clock changes.
"""Bounded local clock correction, shared by the broker and offline tests."""
import math
import time

SOURCES={'browser','qft8-rf'}
def validate(payload, mono=None):
    mono=time.monotonic() if mono is None else mono
    if not isinstance(payload,dict) or not isinstance(payload.get('source'), str) or payload['source'] not in SOURCES:
        raise ValueError('Invalid time source')
    for field in ('epoch_ms','server_mono_ms','rtt_ms','correction_ms'):
        if type(payload.get(field)) not in (int,float) or not -10**15 <= payload[field] <= 10**15 or not math.isfinite(payload[field]):
            raise ValueError('Invalid timing measurement')
    epoch=payload['epoch_ms']
    anchor=payload['server_mono_ms']/1000
    age=mono-anchor
    if not 1704067200000 <= epoch <= 4102444800000:
        raise ValueError('Device clock outside supported 2024-2100 range')
    if not 0<=age<=30:
        raise ValueError('Measurement expired; measure again')
    if not 0<=payload['rtt_ms']<=250:
        raise ValueError('Network delay exceeds 250 ms; measure again')
    correction=payload['correction_ms']
    if payload['source']=='browser' and correction!=0:
        raise ValueError('Browser sync must not include an offset')
    if payload['source']=='qft8-rf' and abs(correction)>7500:
        raise ValueError('RF phase correction must be within +/- 7500 ms')
    return epoch/1000 + age + correction/1000
