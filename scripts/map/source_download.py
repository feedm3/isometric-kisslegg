"""Borrow a cached survey archive or download it for one extraction."""

import shutil
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def source_download(cached, url, keep_downloads=False):
    if cached.is_file():
        yield cached
        return

    cached.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cached.parent, prefix="download-") as directory:
        path = Path(directory) / cached.name
        print(f"Downloading {cached.name}", flush=True)
        with urllib.request.urlopen(url, timeout=90) as response, path.open("wb") as target:
            shutil.copyfileobj(response, target, 1024 * 1024)
        yield path
        # The caller has verified and consumed the archive.
        if keep_downloads:
            path.replace(cached)
