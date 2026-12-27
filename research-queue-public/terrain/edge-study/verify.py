"""Recompute every stored comparison using fractions. Requires Python 3.10 or newer."""
from fractions import Fraction
from hashlib import sha256
from math import floor
from pathlib import Path
import csv
import json
import struct

HERE = Path(__file__).resolve().parent
EDGES = ('north', 'south', 'west', 'east')


def read_csv(name):
    with (HERE / name).open(newline='', encoding='utf-8') as source:
        return list(csv.DictReader(source))


def data():
    file = HERE / 'region.u16'
    if not file.is_file():
        raise SystemExit('Run prepare.py with the pinned raster from the study directory first.')
    raw = file.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != '1da49c9271dc71c90473407fc5b306260251c26c6a4e4523d034751b7711a05a':
        raise ValueError('Unexpected height region')
    z = struct.unpack('<263169H', raw)
    return {
        'north': z[:513],
        'south': z[-513:],
        'west': z[::513],
        'east': z[512::513],
        'affine': [10000 + i for i in range(513)],
        'saw': [10000 + (i * 7) % 19 for i in range(513)],
    }


def interpolate(profile, indices):
    result = []
    for left, right in zip(indices, indices[1:]):
        for i in range(left, right):
            weighted = profile[left] * (right - i) + profile[right] * (i - left)
            result.append(Fraction(weighted, 10 * (right - left)))
    result.append(Fraction(profile[-1], 10))
    assert len(result) == 513
    return result


def verify_edges(profiles):
    rows = read_csv('results.csv')
    cases = {(name, k, direction, rule) for name in profiles for k in (2, 4)
             for direction in ('forward', 'reverse') for rule in ('as_is', 'exact', 'rounded')}
    assert len(rows) == len(cases) == 72
    for row in rows:
        edge, k, method = row['edge'], int(row['stride']), row['rule']
        cases.remove((edge, k, row['order'], method))
        p = profiles[edge]
        if row['order'] == 'reverse':
            p = p[::-1]
        reference = interpolate(p, list(range(0, 513, k)))
        fine = [Fraction(m, 10) for m in p]
        rounded = [Fraction(floor(m * 10 + Fraction(1, 2)), 10) for m in reference]
        surface = {'as_is': fine, 'exact': reference, 'rounded': rounded}[method]
        residuals = [abs(c - r) for c, r in zip(surface, reference)]
        change = [abs(c - f) for c, f in zip(surface, fine)]
        assert sum(v > 0 for v in residuals) == int(row['nonzero'])
        assert Fraction(row['gap_max_m']) == max(residuals)
        assert abs(Fraction(row['gap_mean_m']) - sum(residuals) / 513) <= Fraction(1, 2000000)
        assert Fraction(row['max_move_m']) == max(change)
        assert surface[::k] == fine[::k]
    assert not cases
    summary = json.loads((HERE / 'edge-summary.json').read_text())
    assert summary['input_sha256'] == sha256((HERE / 'region.u16').read_bytes()).hexdigest()
    assert summary['checked_comparisons'] == len(rows)
    assert summary['profile_samples'] == 513 and len(summary['summary']) == 6
    for item in summary['summary']:
        chosen = [r for r in rows if r['edge'] in EDGES and r['order'] == 'forward'
                  and r['rule'] == item['rule'] and int(r['stride']) == item['stride']]
        assert len(chosen) == 4
        assert sum(int(r['nonzero']) for r in chosen) == item['disagreements']
        for source, dest in [('gap_max_m', 'max_gap_m'), ('max_move_m', 'max_move_m')]:
            assert max(float(r[source]) for r in chosen) == item[dest]


def verify_refinement(profiles):
    rows = read_csv('refinement.csv')
    cases = {(name, k, limit) for name in EDGES for k in (2, 4) for limit in (12, 1)}
    assert len(rows) == len(cases) == 16
    for row in rows:
        stride, cap, label = int(row['stride']), int(row['limit_m']), row['edge']
        cases.remove((label, stride, cap))
        indices = list(map(int, row['indices'].split()))
        assert len(indices) == int(row['refined']) == int(row['original']) + int(row['added'])
        assert int(row['original']) == 512 // stride + 1
        assert set(range(0, 513, stride)) <= set(indices)
        assert sorted(set(indices)) == indices and indices[0] == 0 and indices[-1] == 512
        profile = profiles[label]
        result = interpolate(profile, indices)
        worst = max(abs(Fraction(x, 10) - y) for x, y in zip(profile, result))
        assert worst == Fraction(row['worst_m']) and worst <= cap
    assert not cases


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O so that all checks remain enabled.')
    profiles = data()
    verify_edges(profiles)
    verify_refinement(profiles)
    print('72 profile comparisons and 16 refinements match independent calculations.')
