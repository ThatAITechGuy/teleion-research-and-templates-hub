# Sub-Millisecond Sparse Attention for Real-Time Edge Audio Synthesis

## Abstract

Published on March 14, 2026, this study introduces Windowed Block-Sparse Attention (WBSA) for deterministic audio synthesis on consumer ARM processors. Across 12 benchmark genres, WBSA cuts per-frame inference latency from 4.8ms down to 0.72ms while preserving a 99.4 percent spectral correlation with full quadratic attention.

## Methodology

Our architecture partitions 2048-sample audio frames into 32 non-overlapping spectral tiles and routes only the top 4 harmonic energy bands per frame. Each synthesis pass runs deterministically from a fixed 64-bit seed with strict sub-140Hz mono phase locking to guarantee zero club-system phase cancellation.

## Measured Results

In single-thread ARM CPU benchmarks run in February 2026, WBSA achieved 6.67x speedup over baseline dense transformers and reduced peak memory footprint from 412MB to 58MB. Listener blind tests across 480 audio clips recorded an average perceptual clarity score of 4.62 out of 5.0 with zero hard-clipping artifacts above -0.8 dBFS.

## Impact and Availability

All evaluation scripts, synthetic test benchmarks, and verification hashes were released under CC-BY-4.0 in April 2026 to enable reproducible offline audio production workflows.
