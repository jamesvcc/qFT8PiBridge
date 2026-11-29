#!/usr/bin/env python3
"""Read-only Linux appliance benchmark; no tuning or radio interaction."""
import argparse
import json
import os
from pathlib import Path
import time

def snapshot():
    result={}
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            args=path.read_bytes().split(b'\0')
            if not any(b'/usr/local/lib/qft8/' in arg or b'/opt/qft8/' in arg for arg in args[1:]):
                continue
            root=path.parent
            stat=(root/'stat').read_text().rsplit(')',1)[1].split()
            status=dict(line.split(':',1) for line in (root/'status').read_text().splitlines() if ':' in line)
            io=dict(line.split(':',1) for line in (root/'io').read_text().splitlines() if ':' in line)
            result[root.name]={'start':int(stat[19]),'cpu_ticks':int(stat[11])+int(stat[12]),
                'rss_kib':int(status['VmRSS'].split()[0]),
                'switches':int(status['voluntary_ctxt_switches'])+int(status['nonvoluntary_ctxt_switches']),
                'write_bytes':int(io['write_bytes'])}
        except (OSError,ValueError,KeyError,IndexError):
            continue
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=int,default=300)
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    if not 10<=args.seconds<=86400:parser.error('seconds must be 10 to 86400')
    start=time.monotonic();before=snapshot();time.sleep(args.seconds);after=snapshot()
    elapsed=time.monotonic()-start
    common=[pid for pid in before.keys() & after.keys() if before[pid]['start']==after[pid]['start']]
    print(json.dumps({'label':args.label,'seconds':elapsed,'matched_processes':len(common),
        'process_set_changed':set(common)!=set(before) or set(common)!=set(after),
        'cpu_seconds_per_second':sum(after[p]['cpu_ticks']-before[p]['cpu_ticks'] for p in common)/os.sysconf('SC_CLK_TCK')/elapsed,
        'context_switches_per_second':sum(after[p]['switches']-before[p]['switches'] for p in common)/elapsed,
        'write_bytes_per_second':sum(after[p]['write_bytes']-before[p]['write_bytes'] for p in common)/elapsed,
        'rss_kib':sum(after[p]['rss_kib'] for p in common)},indent=2))
if __name__=='__main__':main()
