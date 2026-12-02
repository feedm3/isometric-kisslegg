"""Losslessly compact a sequence of six-byte sprite poses for static delivery."""

import gzip

import numpy as np


def write_poses(path, raw):
    poses = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 6)
    deltas = poses.copy()
    deltas[1:] -= poses[:-1]
    path.write_bytes(gzip.compress(deltas.tobytes(), compresslevel=9, mtime=0))


def read_poses(path, dtype="<i2"):
    deltas = np.frombuffer(gzip.decompress(path.read_bytes()), dtype=np.uint8)
    rows = deltas.reshape(-1, 6).cumsum(axis=0, dtype=np.uint8)
    return rows.view(dtype)
