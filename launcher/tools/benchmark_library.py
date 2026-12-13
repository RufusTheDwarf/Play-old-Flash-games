# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure library filtering on synthetic data without touching a user profile."""

import argparse
import hashlib
import json
import statistics
import sys
import time
from pathlib import Path


def fixture(count):
    return [
        {'id': f'fixture-{index}', 'title': f'Original game {index:06d}',
         'creator': f'Studio {index % 12}', 'year': 2000 + index % 20,
         'category': 'Strategy' if index % 2 else 'Puzzle',
         'categories': ['Offline'], 'tags': ['fixture'],
         '_aliases': (f'fixture-{index}',), '_installed': index % 3 == 0,
         '_status': 'Installed' if index % 3 == 0 else 'Available',
         '_remote': index % 3 != 0, '_imported': False}
        for index in range(count)
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--launcher', type=Path, default=Path(__file__).resolve().parents[1],
                        help='Launcher source directory to benchmark')
    parser.add_argument('--rows', type=int, default=10000)
    parser.add_argument('--repeat', type=int, default=15)
    args = parser.parse_args()
    if not 1 <= args.rows <= 200000 or not 3 <= args.repeat <= 100:
        parser.error('Use 1 to 200000 rows and 3 to 100 repetitions')
    sys.path.insert(0, str(args.launcher.resolve()))
    from flasharchive.library_view import filtered_rows

    rows = fixture(args.rows)
    favorites = [row['id'] for row in rows[::4]]
    cases = {
        'all': ('', '', 'Title', {}),
        'search': ('strategy 2007', '', 'Title', {}),
        'category': ('', 'Puzzle', 'Year', {}),
        'favorites': ('', '', 'Title', {'favorites': True}),
    }
    report = {'rows': args.rows, 'repeat': args.repeat, 'python': sys.version.split()[0],
              'cases': {}}
    for name, (query, category, sort, flags) in cases.items():
        result = filtered_rows(rows, query, category, sort, favorites, **flags)
        expected = tuple(row['id'] for row in result)
        samples = []
        for _ in range(args.repeat):
            start = time.perf_counter_ns()
            result = filtered_rows(rows, query, category, sort, favorites, **flags)
            samples.append((time.perf_counter_ns() - start) / 1_000_000)
            if tuple(row['id'] for row in result) != expected:
                raise RuntimeError('Non-deterministic library result')
        report['cases'][name] = {
            'median_ms': round(statistics.median(samples), 3),
            'min_ms': round(min(samples), 3),
            'max_ms': round(max(samples), 3),
            'count': len(expected),
            'order_sha256': hashlib.sha256('\n'.join(expected).encode()).hexdigest(),
        }
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
