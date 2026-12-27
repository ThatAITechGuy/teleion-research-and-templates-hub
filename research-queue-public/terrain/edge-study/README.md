# What does a seamless terrain edge cost?

A height grid can meet a coarser neighbor with no vertical separation and still move a ridge a long way. This experiment compares four edges of an actual Canadian Rockies surface. The input is quantized to decimetres. The Rust calculations retain quarter-decimetre intermediates so the 2-to-1 and 4-to-1 comparisons are exact.

## Results

Each edge has 513 samples. The four profiles include shared corners. Counts below refer to 2,052 positions in one traversal, including those repeated corners. The reverse traversal is checked separately. The affine and sawtooth controls do not enter the totals.

| Neighbor stride | Original positions with a gap | Largest gap | After exact alignment | After rounding to 0.1 m | Largest rounded gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 | 1,018 | 62.55 m | 0 | 508 | 0.05 m |
| 4 | 1,535 | 132.05 m | 0 | 1,058 | 0.05 m |

Exact alignment assigns intermediate edge vertices to the coarse line. The change to the original data is as large as the gap removed. Rounding the aligned vertices a second time can separate them again. A common set of anchors and shared interpolation at sufficient precision preserves the profile match in this fixture.

## An alternative to moving the ridge

After seeing the first result, we added a bounded-error alternative. Recursively split a segment at its midpoint if any original sample deviates by more than the threshold. Retain each original coarse anchor. At stride 4 the four coarse polylines start with 516 vertices in total. A 12 m cap required 1,000 vertices, while a 1 m cap required 1,890. The original fine profiles have 2,052. The three figures include repeated corners. The test measures geometric error at sample locations only. It makes no claim about GPU time, the visibility of cracks, watertight topology, lighting, or interpolation away from the edges.

| Initial stride | Initial vertices | At most 12 m | At most 1 m |
| --- | ---: | ---: | ---: |
| 2 | 1,028 | 1,205 | 1,893 |
| 4 | 516 | 1,000 | 1,890 |

## Run locally

Use a writable copy with Rust 2021 edition support, plus Python 3.10 or later for independent verification. The checked compiler was rustc 1.100.1. No Rust packages, network or API key are needed for the test. Use the included region.u16 if available. Files in the source-only version can be prepared with prepare.py and a local copy of the specified TIFF.

```
rustc --edition 2021 --test edge.rs -o check-edge
./check-edge
rustc --edition 2021 --test refine.rs -o check-refine
./check-refine
rustc --edition 2021 -O edge.rs -o edge
rustc --edition 2021 -O refine.rs -o refine
./edge region.u16 > local.csv
./refine region.u16 > local-refinement.csv
diff -u results.csv local.csv
diff -u refinement.csv local-refinement.csv
python3 verify.py
```

The verifier uses exact Python fractions to recompute 72 profile comparisons plus 16 refinement checks. To rebuild the input with Pillow, run `python3 prepare.py /path/to/the/file.tif`. It creates region.u16 in the working directory and checks the input and output hashes. The private portable package includes the quantized region. The version for source review omits the input and the generated surface.

## Evidence

The Godot [LiteTerrain README](https://github.com/MrKrob00/LiteTerrain/blob/ce0a29db960d6315255a1e72206887051204ff2e/README.md) describes moving fine edges to their coarser neighbors. The [Bevy terrain notes](https://github.com/kurtkuehnert/bevy_terrain/blob/5a88daf4a4199e0d33d960141ff3be9a1147fbf8/docs/implementation.md) discuss geometry and chunked clipmaps separately. This is an independent one-dimensional fixture. We reviewed the upstream descriptions and license files but did not run either implementation.

The source is the [N51 W117 Copernicus GLO-90 file](https://copernicus-dem-90m.s3.amazonaws.com/Copernicus_DSM_COG_30_N51_00_W117_00_DEM/Copernicus_DSM_COG_30_N51_00_W117_00_DEM.tif) retrieved on December 27, 2026. Input columns 180 through 692 and rows 375 through 887 are zero based and inclusive. See [the AWS listing](https://registry.opendata.aws/copernicus-dem/), [dataset DOI](https://doi.org/10.5270/ESA-c5d3d65) and [source terms](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved
