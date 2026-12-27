# Three terrain checks before a flythrough

A hillshade seam, a missing valley and an unexpectedly heavy crop can look like rendering problems. These tests separate filter extent, pixel validity and data layout. They use different fixtures and answer separate questions.

## T04 follow-up · Does a one-pixel border always suffice?

No. The [original example](../hillshade.py) used central differences one sample from each point. This follow-up doubles that distance. It compares four quadrants with a full synthetic grid and checks the complete band of pixels affected by each stencil. The test counts a difference of more than one grayscale level as an error.

| Grid | Stencil radius | Overlap | Border samples | Errors | Largest difference |
|---|---:|---:|---:|---:|---:|
| 256 × 256 | 1 | 0 | 1,020 | 975 | 46 |
| 256 × 256 | 1 | 1 | 1,020 | 0 | 0 |
| 256 × 256 | 2 | 0 | 2,032 | 1,926 | 48 |
| 256 × 256 | 2 | 1 | 2,032 | 991 | 22 |
| 256 × 256 | 2 | 2 | 2,032 | 0 | 0 |

Compare rows within a radius. The wider stencil can reach more pixels. For these single-pass derivatives, reading a border as wide as the stencil and cropping after shading reproduces the reference exactly. More complicated pipelines may need more context. [Code](seams.py) · [All 18 comparisons](seams.csv)

## T05 · What happens if zero means missing?

A synthetic 8 × 8 grid contains eight real zero elevations and four deliberately missing cells with a mix of zero, negative and positive placeholder values. A separate mask marks which heights may participate in a triangle. The study writes the heights and validity to two in-memory TIFFs with a fixed integer bias on the heights, reads them back and compares the resulting vertices and faces against the source geometry.

| Import rule | Valid cells lost | Invalid cells admitted | Extra faces | Missing faces |
|---|---:|---:|---:|---:|
| Keep every cell | 0 | 4 | 24 | 0 |
| Drop every zero | 8 | 2 | 12 | 36 |
| Read the mask | 0 | 0 | 0 | 0 |

The explicit mask passed all six fixtures, including rectangular and empty grids. The experiment assumes the mask itself is correct. It does not test embedded georeferencing, resampling or a particular GIS product. For external files, verify the mask convention before import. See [Rasterio’s explanation of validity masks](https://rasterio.readthedocs.io/en/stable/topics/masks.html). [Code](masks.py) · [All fixtures](masks.csv)

## T07 · How much does a 512 × 512 window transfer?

A full-resolution window in the N51 W117 GLO-90 file covered 27.31% of the raster’s pixels but transferred 73.85% of the file by HTTP body bytes. The 800 × 1,200 raster has a single internal tile measuring 2,048 × 2,048. A range reader must fetch that compressed block even for a small crop. The unused overviews can still be skipped.

| Request | HTTP body bytes |
|---|---:|
| Directory prefix | 8,192 |
| Compressed full-resolution block | 2,647,722 |
| Range total | 2,655,914 |
| Full download | 3,596,410 |
| Saved by the range approach | 940,496 |

Both the 512 × 512 and 128 × 128 center crops matched the full-file samples byte for byte. The smaller crop was checked in memory using the same block. The two tests of the full procedure agreed. This compares a specific file layout and client request plan. It excludes response headers, elapsed time, server cache state and RAM. A different object, crop, overview level or library can change the result.

[Code](window.py) · [Pinned input and measurements](window.json) · [AWS layout notes](https://copernicus-dem-90m.s3.amazonaws.com/readme.html)

Copernicus Digital Elevation Model (DEM) was accessed on 2026-12-27 from [the AWS registry](https://registry.opendata.aws/copernicus-dem/). This directory contains code and measurements only. See the registry for source terms. No elevation files are bundled.

## Reproduction

Run from this directory with Python 3.10 or later, with assertions enabled. The seams example needs the standard library and the two original hillshade files one directory up. The remaining scripts were tested with Python 3.12.16 and Pillow 13.0.0 with libtiff. The optional network check requires curl.

```sh
python3 seams.py > local-seams.csv
diff -u seams.csv local-seams.csv
python3 masks.py > local-masks.csv
diff -u masks.csv local-masks.csv
python3 window.py
```

The last command only prints usage. The following opt-in check reads about 6.25 MB over HTTPS into memory and verifies the original object version and file checksum. It should stop if the source changes.

```sh
python3 window.py --read-public-tile > local-window.json
diff -u window.json local-window.json
```


## Follow-up · Joining two levels of detail

[The Rust edge study](edge-study/README.md) compares a full profile with samples taken every second and fourth point. On the four-way grid, bringing every fine edge vertex onto the coarse segment eliminated the measured gap but moved one sample by 132.05 m. A bounded refinement kept the worst edge displacement at 12 m or less by using 1,000 profile vertices in place of 516. The profiles include repeated corners. See the study notes for the exact source, controls and limits.
