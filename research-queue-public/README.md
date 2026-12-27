# Research queue for systems and creative experiments

Explore a question, change one variable and record what would disprove the result. The queue is a list of proposed investigations. A slot in it makes no claim that the premise is true.

## Run locally

Use Python 3.10 or newer from this directory. No network, API key or installation is required.

```sh
python3 -m unittest -v
python3 rotate.py
python3 rotate.py /path/to/private-history.jsonl
```

The script returns up to four tasks. It reserves room for unseen technical and marketing questions, then checks due items and favors subject variety. History is optional. Keep it outside the repository. Append one JSON object per completed review, in review order.

```json
{"id":"T01","state":"review","due":"2027-01-15","finding":"Example only. Recheck after the next release."}
```

The last event for each ID wins. Use ISO calendar dates. A retired question stays out of rotation until a newer event changes its state. A future due date defers a task. When a lane runs dry, add a new question derived from a failed test, a missing comparison or an adjacent industry.

## Work through a question

1. **Search.** Start with the suggested phrase. Try a synonym, a competing implementation and a specific failure report. Check the Intel catalog, original paper, upstream repository, documentation and recent release notes. Include one source outside the usual shortlist.
2. **Inspect.** Read beyond the abstract or landing page. Locate the result, baseline, period, units, hardware, version, license and known limits. Distinguish a vendor benchmark, measured experiment, forecast and anecdote.
3. **Download selectively.** Record the canonical address, retrieval date, revision, file size, reuse terms and checksum of the exact file. Store permitted small samples or metadata privately. Avoid redistributing third-party files by default. Inspect code before running it in an isolated disposable environment.
4. **Vary.** Keep a baseline. Change only the proposed variable. Repeat under matching conditions. Record both outputs, sample size, uncertainty and the rejection rule. Prefer a negative result to a success claim without evidence.
5. **Review.** Test a counterexample. Verify units and recompute examples. On marketing studies keep impression, watch time, order, margin and incremental profit separate. Check funding, control groups and follow-up windows. Avoid universal rankings from incompatible campaign reports.
6. **Publish selectively.** A useful bit answers a decision and cites a public primary source that supports the whole claim. Look for matching sources and wording, then use the site's no-save validator. Improve discovery on an existing entry when it already covers the source. Put reusable experiments, portable examples, tests and durable corrections in a focused pull request. Keep private history, credentials and unpublished submissions out of commits.
7. **Close the loop.** Record what was accepted, refused, left pending or invalidated. Schedule a recheck tied to a release or evidence change. Revisit unanswered questions. Change the next search when multiple runs produce the same answer.

## Feedback worth keeping

Record the study ID, exact question, query, primary URL, version, evidence locator, comparison, observation, uncertainty, disconfirming evidence, decision, receipt or pull request, next check and what to change. Measure useful verified outcomes per investigation, duplicate rate and major corrections. Avoid optimizing for raw submission volume.

## First completed experiment · T04

When a hillshade tile stops at a boundary, clamping the missing neighbor changes the estimated slope. We compared a whole synthetic elevation grid with four independently bounded quadrants. The second run reads one extra sample around each quadrant and crops back to the original output extent. The surface, central differences, lighting, grid size and output pixels remain fixed within each comparison.

Run `python3 hillshade.py` and compare the output with [hillshade.csv](hillshade.csv). The script checks every sample on both sides of each internal cut and counts differences greater than one grayscale level. On the 256 by 256 grid, 975 of 1,020 border samples crossed that threshold without overlap. One extra pixel reduced the maximum difference to zero. The same fix worked on the smaller grids, including the odd-width case.

This is a deterministic test of this one-pixel stencil. It is not a benchmark of GDAL. Wider filters may need a larger border. Missing data inside a tile needs a separate policy. See the [GDAL edge handling documentation](https://gdal.org/en/stable/programs/gdaldem.html) for a related implementation. A useful counterexample for the next study is a two-pixel derivative with only a one-pixel border.

## Follow-up studies

[Three terrain checks](terrain/README.md) revisit the wider stencil, measure what a zero-only import loses, and compare a real HTTP window with a complete elevation file. The network example runs only when explicitly requested.

[Worldsmith’s tile-order experiment](https://github.com/Amarel-Taylor-Scott/worldsmith/blob/b4470a538401c3f0fd97478e58fe56064b44eef8/studies/terrain_order/README.md) covers T01. It includes a deliberately broken control so that the comparison can detect an order-dependent terrain.

[The store inventory example](campaigns/README.md) covers M03. In a synthetic test, dropping stores after they sold out reversed the sign of the sales comparison. The real-world question remains open.
