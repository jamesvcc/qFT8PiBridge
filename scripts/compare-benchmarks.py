#!/usr/bin/env python3
"""Compare matched steady-state benchmark JSON files, optionally enforce budgets."""
import argparse
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path)
    p.add_argument('--max-regression',type=float,default=None,help='Allowed percent regression; omit for reporting only')
    args=p.parse_args()
    a,b=(json.loads(path.read_text()) for path in (args.baseline,args.candidate))
    if any(x['process_set_changed'] or not x['matched_processes'] for x in (a,b)):
        p.error('Process set changed or no services matched; repeat measurement')
    failed=False
    for key in ('cpu_seconds_per_second','context_switches_per_second','write_bytes_per_second','rss_kib'):
        old,new=a[key],b[key]
        change=(new-old)/old*100 if old else None
        print(f'{key}: {old:.3f} -> {new:.3f}; '+(f'{change:+.1f}%' if change is not None else 'zero baseline'))
        if args.max_regression is not None and (change is not None and change>args.max_regression or old==0 and new>0):
            failed=True
    raise SystemExit(1 if failed else 0)
if __name__=='__main__':main()
