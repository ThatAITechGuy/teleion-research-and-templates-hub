"""T07. Reproduce one HTTP window-size measurement. Network access is opt-in.

This intentionally supports only one pinned public GLO-90 image layout.
Neither the image nor any crop is written to disk.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import struct
import subprocess

NAME = 'Copernicus_DSM_COG_30_N51_00_W117_00_DEM'
URL = f'https://copernicus-dem-90m.s3.amazonaws.com/{NAME}/{NAME}.tif'
ENTITY = '"cfaad14a9341c174dba1e79c83f21ad3"'
SIZE = 3596410
DIGEST = 'ddb10850e2a485ffab5a989cd7c142baad3cb90ac2a343a148616275730c19df'


def fetch(offset, count):
    if not (0 <= offset < SIZE and 0 < count <= SIZE - offset):
        raise ValueError('Bad window')
    end = offset + count - 1
    args = ['curl', '-q', '--proto', '=https', '-fsS', '--max-time', '45',
            '--max-filesize', str(count), '-H', 'Accept-Encoding: identity',
            '-H', 'If-Match: ' + ENTITY, '-D', '-']
    if count != SIZE:
        args.extend(['--range', f'{offset}-{end}'])
    result = subprocess.run(args + [URL], capture_output=True, check=True)
    raw, data = result.stdout.split(b'\r\n\r\n', 1)
    while data.startswith(b'HTTP/'):
        raw, data = data.split(b'\r\n\r\n', 1)
    lines = raw.decode('latin1').lower().splitlines()
    if len(data) != count or 'etag: ' + ENTITY not in lines:
        raise ValueError('Unexpected object or size')
    status = lines[0].split()[1]
    if count != SIZE:
        window = f'content-range: bytes {offset}-{end}/{SIZE}'
        if status != '206' or window not in lines:
            raise ValueError('Unexpected range response')
    elif status != '200':
        raise ValueError('Expected a complete response')
    return data


def tile_directory(prefix):
    """Extract scalar fields from the first IFD of this little-endian TIFF."""
    if prefix[:4] != b'II*\x00':
        raise ValueError('Unexpected TIFF header')
    pos = struct.unpack_from('<I', prefix, 4)[0]
    count = struct.unpack_from('<H', prefix, pos)[0]
    if pos + 2 + 12 * count > len(prefix):
        raise ValueError('Directory does not fit in the header read')
    tags = {}
    for i in range(count):
        tag, typ, n, value = struct.unpack_from('<HHII', prefix, pos + 2 + 12 * i)
        if n == 1 and typ in (3, 4):
            tags[tag] = value
    shape = [tags.get(k) for k in (256, 257, 322, 323, 258, 277)]
    if shape != [800, 1200, 2048, 2048, 32, 1]:
        raise ValueError('Object layout changed')
    return tags[324], tags[325]


def crops(buffer):
    from PIL import Image
    with Image.open(buffer) as image:
        if image.mode != 'F' or image.size != (800, 1200):
            raise ValueError('Unexpected full-resolution image')
        return {size: image.crop((400-size//2, 600-size//2,
                                  400+size//2, 600+size//2)).tobytes()
                for size in (128, 512)}


def measure():
    header = fetch(0, 8192)
    offset, count = tile_directory(header)
    if offset < len(header) or offset + count > SIZE:
        raise ValueError('Invalid tile span')
    payload = fetch(offset, count)
    # The zero-filled buffer represents unloaded bytes. Only the full-resolution
    # image is decoded, never an overview. This is not a memory benchmark.
    partial = BytesIO(bytes(SIZE))
    partial.write(header)
    partial.seek(offset)
    partial.write(payload)
    partial.seek(0)
    whole = fetch(0, SIZE)
    if sha256(whole).hexdigest() != DIGEST:
        raise ValueError('Source revision mismatch')
    if whole[:len(header)] != header or whole[offset:offset+count] != payload:
        raise ValueError('Range request data mismatch')
    a, b = crops(partial), crops(BytesIO(whole))
    if a != b:
        raise AssertionError('Pixel mismatch')
    transfer = len(header) + len(payload)
    if transfer >= SIZE:
        raise AssertionError('No byte saving')
    return {'source': URL, 'sha256': DIGEST, 'header_bytes': len(header),
            'tile_offset': offset, 'block_bytes': count, 'ranged_bytes': transfer,
            'whole_bytes': SIZE, 'saved_bytes': SIZE-transfer,
            'saved_percent': round((SIZE-transfer)*100/SIZE, 3),
            'matches': sorted(a), 'mismatched_samples': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--read-public-tile', action='store_true',
                        help='Read approximately 6.25 MB total from the pinned source.')
    if parser.parse_args().read_public_tile:
        print(json.dumps(measure(), indent=2))
    else:
        parser.print_help()
