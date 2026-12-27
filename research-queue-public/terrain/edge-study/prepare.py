"""Build the specific 513 x 513 decimetre sample. Requires Pillow and a local TIFF."""
from pathlib import Path
import hashlib
import struct
import sys

from PIL import Image

source = Path(sys.argv[1])
expected_file = 'ddb10850e2a485ffab5a989cd7c142baad3cb90ac2a343a148616275730c19df'
expected_grid = '1da49c9271dc71c90473407fc5b306260251c26c6a4e4523d034751b7711a05a'
if source.stat().st_size != 3596410 or hashlib.sha256(source.read_bytes()).hexdigest() != expected_file:
    raise SystemExit('Expected the pinned GLO-90 file for N51 W117')
with Image.open(source) as t:
    if t.mode != 'F' or t.size != (800, 1200):
        raise SystemExit('Unexpected raster type or size')
    grid = t.crop((180, 375, 693, 888))
    values = (round(10 * grid.getpixel((x, y))) for y in range(513) for x in range(513))
    output = struct.pack('<263169H', *values)
if hashlib.sha256(output).hexdigest() != expected_grid:
    raise SystemExit('Sample extraction mismatch')
target = Path('region.u16')
if target.exists() and target.read_bytes() != output:
    raise SystemExit('Use an empty output directory')
if not target.exists():
    target.write_bytes(output)
print(len(output), expected_grid)
