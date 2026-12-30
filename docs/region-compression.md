# Regional geometry compression

The [regional publisher](../scripts/map/vector_region.py) compares two gzip
encodings of each finished cell. It reuses the ordinary gzip from the cache
or the last artwork pass and keeps it whenever the alternative is the same
size or larger. Both full builds and `vector_region.py --publish` make this
choice after removing street objects covered by inspection tiles and adding
[ground marks](../scripts/map/ground_marks.py). The shared `trees.pack`
passes through unchanged.

The [cell format](rendering.md#close-zoom) combines four kinds of
data with different character distributions. Paths and shadows contain SVG
commands, light samples use base64, meshes and crowns contain decimal
coordinates, and the final fields describe the elevation grid and path scale.
The second encoder starts a DEFLATE block before fields 2, 3 and 5, counting
from zero. Each group can use its own Huffman codes. `Z_BLOCK` retains the
compression history inside one gzip member. The encoder uses level 9,
memory level 7 and `Z_FILTERED`. Both outputs use a zero timestamp and
OS byte 255.

The committed survey was generated with Python 3.13.18 and Apple zlib
1.2.12. Byte-for-byte reproduction of compressed files requires the same
zlib build. A different encoder can change some gzip bytes and invalidate
the corresponding delivery URLs even when the artwork is identical.
The static website build ships the committed bytes as supplied.

The encoder serializes whole JSON fields independently. It checks that
joining them reproduces the exact input bytes, including number spelling,
ordering and whitespace. An older cache with different formatting keeps its
original payload. Reading the tree flag here saves a second pass over every
published file when generating `geometry.json`. The
[static export](../scripts/map-bundles.mjs) copies the selected bytes into
the delivery files. The [browser](../src/lib/regional-geometry.ts) still
uses a single `DecompressionStream("gzip")` per cell.

## Verification

Run `.venv/bin/python -m unittest discover -s scripts/map -p test_region_compression.py`.
The tests cover the Zaisenhofen yards and a dense town cell, verify the
uncompressed bytes, and reject trailing members. An isolated publication
of cell `6/6` exercises both inspection pruning and pitch markings.

On the 1,479-cell survey used to compare encoders on 29 December 2026,
1,460 cells shrank and 19 kept their original gzip. The total fell from
14,045,845 to 13,011,429 bytes. Python and Node 26 Web Streams recovered
identical JSON bytes in every cell. These figures describe the complete
survey before the new yard artwork. A deployment selects only reachable
cells, and a single view downloads a subset of those.

On the new 0.49.5 artwork, the same comparison covers 1,479 cells. Both
encoders received the same JSON for each cell. The new encoding reduced
1,460 of them and kept the original gzip for 19. Across the survey this
reduced 14,133,640 bytes to 13,101,804 (7.30%). A Web Streams decode
matched the uncompressed SHA-256 for every cell. The static export ships
1,428 of those cells. Their size fell from 12,020,385 to 11,102,528 bytes
(7.64%). These figures exclude the shared tree model.
