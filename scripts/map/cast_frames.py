"""Tell the browser which base frames show a vehicle that casts a shadow."""


def arrange(codes, casts):
    """Group the base frames of every model behind its unclipped frame.

    `codes` holds the signed model code of each base frame, negative where
    scenery hides part of the model. `casts` maps the code of a vehicle to
    its solid in src/lib/cast-shadow.ts and its heading out of 32. Returns
    the new frame order and, per solid, flat triples of first frame, frame
    count and heading. The browser draws the shadow at run time and hides it
    with the samples that a clipped frame lacks against the first of its run.
    """
    if not casts:
        return list(range(len(codes))), {}
    order = sorted(range(len(codes)), key=lambda i: (abs(codes[i]), codes[i] < 0))
    arranged = [codes[i] for i in order]
    runs = {}
    for code, (kind, heading) in sorted(casts.items()):
        if code not in arranged:
            raise ValueError(f"Vehicle model {code} has no unclipped base frame")
        count = sum(abs(other) == code for other in arranged)
        runs.setdefault(kind, []).extend((arranged.index(code), count, heading))
    return order, runs


def reorder(records, order):
    """Point six-byte poses at the rearranged frames."""
    import numpy as np

    poses = np.frombuffer(bytes(records), dtype="<u2").reshape(-1, 3).copy()
    rank = np.empty(len(order), dtype="<u2")
    rank[order] = np.arange(len(order))
    poses[:, 2] = rank[poses[:, 2]]
    return poses.tobytes()
