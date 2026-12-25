"""Print an A/B/B/A comparison from the downloaded Stats trace artifact (no Android/ADB needed).
Do not compare instantaneous FPS, include warm-up or silently treat a capped run as uncapped.
"""
import argparse
import json
from pathlib import Path
from statistics import median

from metrics import summarize


def compare(record, captures):
    conditions = record['conditions']
    order = ('A1', 'B1', 'B2', 'A2')
    if set(conditions) != set(order) or set(captures) != set(order) or record['restored'] is not True:
        raise ValueError('Need four complete conditions including restored baseline')
    header = ['| Take | Profile | Intervals | Seconds | FPS | Median ms | p95 ms | Worst ms | >33.3 ms | Tap → observed Pause, median ms |',
              '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    wall = {}
    for key in order:
        r, stamps = conditions[key], captures[key]
        if not all(type(n) is int and n > 0 for n in stamps):
            raise ValueError(f'{key}: invalid buffer timestamps')
        actual = summarize(stamps)
        if any(r.get(k) != v for k, v in actual.items()):
            raise ValueError(f'{key}: summary does not match raw timestamps')
        if (r['limit'], r['limitText']) != ('finite 144', 'FPS Limit (144)'):
            raise ValueError(f'{key}: no verified 144 control')
        bounds = r['pauseObservedMs']
        if len(bounds) != 3 or not all(t > 0 for t in bounds):
            raise ValueError(f'{key}: incomplete Pause trials')
        wall[key] = (stamps[-1] - stamps[0]) / 1e9
        profile = 'on' if key.startswith('B') else 'off'
        header.append('| {} | {} | {} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {:.2f} | {} | {:.1f} |'.format(
            key, profile, r['intervals'], wall[key], r['fps'], r['medianMs'],
            r['p95Ms'], r['longestMs'], r['over33ms'], median(bounds)))
    rate = {p: sum(len(captures[p+i])-1 for i in ('1','2')) / sum(wall[p+i] for i in ('1','2')) for p in ('A','B')}
    return '\n'.join(header) + (f"\n\nThroughput across both windows: off {rate['A']:.2f} FPS; on {rate['B']:.2f} FPS "
        f"({100*(rate['B']/rate['A']-1):+.1f}% on this device). The denominator is elapsed time, not a count of meter readings.\n\n"
        "Condition: FPS Limit (144), **not uncapped**. Android 14 software-rendered emulator; Performance Stats enabled for every take. "
        "Pause times include ADB, capture and detection. Neither temperature nor physical input-to-display latency was measured.\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact', type=Path, help='Extracted directory containing benchmark.json and the four -timestamps.json files')
    folder = parser.parse_args().artifact
    read = lambda name: json.loads((folder / name).read_text())
    print(compare(read('benchmark.json'), {k:read(k+'-timestamps.json') for k in ('A1','B1','B2','A2')}))

if __name__ == '__main__':
    main()
