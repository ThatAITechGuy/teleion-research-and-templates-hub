"""T05 tests an explicit validity plane for synthetic elevation rasters.

Pillow is required only for the TIFF round trip. No files are downloaded.
"""
from array import array
import csv
from io import BytesIO
import sys


def roundtrip(heights, keep, width, height):
    """Write a biased integer raster and a separate byte mask to in-memory TIFFs."""
    from PIL import Image

    if len(heights) != width * height or len(keep) != width * height:
        raise ValueError('Unexpected grid shape')
    values = array('H', (x + 32768 for x in heights))
    if sys.byteorder != 'little':
        values.byteswap()
    shape = width, height
    image = Image.frombytes('I;16', shape, values.tobytes())
    mask = Image.frombytes('L', shape, bytes(255 if flag else 0 for flag in keep))
    recovered = []
    for source in (image, mask):
        with BytesIO() as stream:
            source.save(stream, format='TIFF', compression='raw')
            stream.seek(0)
            with Image.open(stream) as result:
                assert result.size == shape
                recovered.append([result.getpixel((x, y))
                                  for y in range(height) for x in range(width)])
    return [n - 32768 for n in recovered[0]], [v != 0 for v in recovered[1]]


def triangles(width, height, ok):
    """Use one fixed diagonal per grid cell and omit faces touching any hole."""
    out = set()
    for y in range(height - 1):
        for x in range(width - 1):
            i = y * width + x
            faces = [(i, i + width, i + 1), (i + 1, i + width, i + width + 1)]
            out.update(t for t in faces if all(ok[k] for k in t))
    return out


def sample(width, height, holes, fill):
    size = width * height
    valid = [k not in holes for k in range(size)]
    z = [k % width - k // width for k in range(size)]
    for i, k in enumerate(sorted(holes)):
        z[k] = [0, -12, 0, 9][i % 4] if fill is None else fill
    data, mask = roundtrip(z, valid, width, height)
    truth = triangles(width, height, valid)
    for label, proposal in [('all', [True] * size),
                            ('nonzero', [x != 0 for x in data]), ('mask', mask)]:
        implied = triangles(width, height, proposal)
        lost = sum(t and not p for t, p in zip(valid, proposal))
        invented = sum(p and not t for t, p in zip(valid, proposal))
        changed = sum(z[k] != data[k] for k, t in enumerate(valid) if t)
        delta = lost, invented, changed, len(implied - truth), len(truth - implied)
        if label == 'mask' and any(delta):
            raise ValueError('Mask round trip failed')
        yield (label, *delta)


if __name__ == '__main__':
    table = csv.writer(sys.stdout, lineterminator='\n')
    table.writerow(['test', 'rule', 'valid_lost', 'false_vertices', 'value_errors',
                    'false_faces', 'missing_faces'])
    gaps = {12, 22, 25, 42}
    for name, w, h, holes, fill in [
        ('mixed', 8, 8, gaps, None), ('zero', 8, 8, gaps, 0),
        ('high', 8, 8, gaps, 30000), ('rectangle', 7, 11, {9, 12, 26}, None),
        ('all-valid', 8, 8, set(), None), ('empty', 8, 8, set(range(64)), 1)
    ]:
        for row in sample(w, h, holes, fill):
            table.writerow([name, *row])
