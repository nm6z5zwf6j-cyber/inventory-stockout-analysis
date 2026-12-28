"""Synthetic inventory analysis: complete daily snapshots only."""
import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

FIELDS = ('date', 'sku', 'opening', 'received', 'sold', 'closing', 'unfulfilled')

def read_data(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError('incorrect header')
        rows = list(reader)
    if not rows:
        raise ValueError('empty dataset')
    keys = set()
    by_sku = defaultdict(list)
    for r in rows:
        if None in r or any(v is None for v in r.values()) or not r['sku'].strip():
            raise ValueError('malformed row')
        day = date.fromisoformat(r['date'])
        if day.isoformat() != r['date'] or (day, r['sku']) in keys:
            raise ValueError('noncanonical date or duplicate')
        keys.add((day, r['sku']))
        for k in FIELDS[2:]:
            if not r[k].isascii() or not r[k].isdigit():
                raise ValueError('nonnegative integers required')
            r[k] = int(r[k])
        if r['opening'] + r['received'] - r['sold'] != r['closing']:
            raise ValueError('inventory balance mismatch')
        by_sku[r['sku']].append((day, r))
    days = {day for day, _ in keys}
    for sku, seq in by_sku.items():
        seq.sort(key=lambda x: x[0])
        if {d for d, _ in seq} != days:
            raise ValueError('missing sku day')
        for (d1, a), (d2, b) in zip(seq, seq[1:]):
            if d2 - d1 != timedelta(days=1) or a['closing'] != b['opening']:
                raise ValueError('missing day or inconsistent opening')
    return rows

def summarize(rows):
    totals = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        t = totals[r['sku']]
        t[0] += 1
        t[1] += r['sold']
        t[2] += r['unfulfilled']
        t[3] += r['closing'] == 0
    return dict(sorted(totals.items()))

if __name__ == '__main__':
    for sku, metrics in summarize(read_data(Path(__file__).parent / 'generated.csv')).items():
        print(sku, metrics)
