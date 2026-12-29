"""Index the physical survey tiles selected at each zoom level."""


def tile_manifest(cells, span):
    # Contiguous column runs per row keep the source lookup compact.
    rows = {}
    for x, y in sorted(cells, key=lambda cell: (cell[1], cell[0])):
        runs = rows.setdefault(y, [])
        if runs and runs[-1][1] == x:
            runs[-1][1] += 1
        else:
            runs.append([x, x + 1])
    return {"span": span, "rows": rows}
