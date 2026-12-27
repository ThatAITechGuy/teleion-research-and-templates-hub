"""T38 tests the larger stencil that the first hillshade experiment left open."""
import csv
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hillshade import sample


def compare(size, radius, overlap):
    grid = [[sample(x, y) for x in range(size)] for y in range(size)]
    half = size // 2

    def shade(x, y, area):
        left, right, top, bottom = area
        dx = grid[y][min(x + radius, right)] - grid[y][max(x - radius, left)]
        dy = grid[min(y + radius, bottom)][x] - grid[max(y - radius, top)][x]
        dx /= 2 * radius
        dy /= 2 * radius
        light = (dx + dy + 2) / math.sqrt(6 * (1 + dx * dx + dy * dy))
        return round(255 * min(1, max(0, light)))

    def interval(i):
        if i < half:
            return 0, half - 1 + overlap
        return half - overlap, size - 1

    # Include the interior neighbors touched by the wider stencil. Count each
    # pixel in the intersection of the two border bands once.
    band = range(half - radius, half + radius)
    border = {(x, y) for x in band for y in range(size)}
    border.update((y, x) for x in band for y in range(size))
    whole = (0, size - 1, 0, size - 1)
    errors = [abs(shade(x, y, whole) - shade(x, y, interval(x) + interval(y)))
              for x, y in border]
    assert len(errors) == size**2 - (size - 2 * radius)**2
    if overlap >= radius:
        assert max(errors) == 0
    return [len(errors), sum(v > 1 for v in errors), max(errors)]


def run():
    original = Path(__file__).resolve().parents[1] / 'hillshade.csv'
    with original.open(newline='') as source:
        baseline = list(csv.reader(source))[1:]
    table = csv.writer(sys.stdout, lineterminator='\n')
    table.writerow(['size', 'radius', 'overlap', 'edge_samples', 'error_above_one', 'max_error'])
    for size in (64, 127, 256):
        for radius in (1, 2):
            for overlap in (0, 1, 2):
                result = compare(size, radius, overlap)
                if radius == 1 and overlap <= 1:
                    assert list(map(str, [size, overlap, *result])) in baseline
                table.writerow([size, radius, overlap, *result])


if __name__ == '__main__':
    run()
