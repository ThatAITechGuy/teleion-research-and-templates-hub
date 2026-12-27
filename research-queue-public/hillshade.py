"""T04. Compare four local hillshade tiles to one whole grid. Standard library."""
from math import cos, sin, sqrt


def sample(x, y):
    return 11*sin(x/5) + 7*cos(y/3) + 3*sin((x+y)/7)


def shade(x, y, bounds):
    """Central differences with samples clamped to the available rectangle."""
    left, top, right, bottom = bounds
    dx = (sample(min(x+1, right), y) - sample(max(x-1, left), y)) / 2
    dy = (sample(x, min(y+1, bottom)) - sample(x, max(y-1, top))) / 2
    light = (dx+dy+2) / sqrt(6*(1+dx*dx+dy*dy))
    return round(255*max(0, min(1, light)))


def compare(size, overlap):
    """Inspect the union of the two rows and two columns touching internal cuts."""
    mid = size//2
    cut = (mid-1, mid)
    errors = []
    for y in range(size):
        for x in range(size):
            if x not in cut and y not in cut:
                continue
            x0, x1 = (0, mid-1) if x < mid else (mid, size-1)
            y0, y1 = (0, mid-1) if y < mid else (mid, size-1)
            bounds = (max(0, x0-overlap), max(0, y0-overlap),
                      min(size-1, x1+overlap), min(size-1, y1+overlap))
            ref = shade(x, y, (0, 0, size-1, size-1))
            errors.append(abs(ref - shade(x, y, bounds)))
    return len(errors), sum(e > 1 for e in errors), max(errors)


if __name__=='__main__':
    print('size,overlap,edge_pixels,error_above_one,max_gray_error')
    for n in (64, 127, 256):
        for halo in (0, 1):
            result = compare(n, halo)
            print(n, halo, *result, sep=',')
            assert result[0] == 4*n-4
            assert result[1] > 0 if halo == 0 else result[2] == 0
