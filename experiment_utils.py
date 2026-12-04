"""Common dataset and atomic artifact helpers for research scripts."""
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
IMAGES = {"Lena": "lena_gray_512.tif", "Cameraman": "cameraman.tif",
          "Peppers": "peppers.png", "Baboon": "baboon.png"}
PAPER_PSNR = {
    ("Lena", .1): 43.11, ("Lena", .5): 33.26, ("Lena", .9): 26.03,
    ("Cameraman", .1): 38.49, ("Cameraman", .5): 28.39, ("Cameraman", .9): 22.23,
    ("Peppers", .1): 42.72, ("Peppers", .5): 32.89, ("Peppers", .9): 25.67,
    ("Baboon", .1): 31.99, ("Baboon", .5): 23.88, ("Baboon", .9): 18.97,
}


def check_args(parser, args):
    if any(not np.isfinite(d) or not 0 <= d <= 1 for d in args.densities):
        parser.error("densities must be finite and in [0, 1]")
    if len(set(args.densities)) != len(args.densities):
        parser.error("duplicate densities are not allowed")
    if hasattr(args, "seeds"):
        if not args.seeds or min(args.seeds) < 0 or len(set(args.seeds)) != len(args.seeds):
            parser.error("seeds must be distinct non-negative integers")


def load_images(names, directory=None):
    directory = Path(directory) if directory else ROOT / "images"
    loaded = {}
    for name in names:
        path = directory / IMAGES[name]
        if not path.is_file():
            raise FileNotFoundError(f"Missing dataset image: {path}")
        with Image.open(path) as image:
            loaded[name] = np.array(image.convert("L"), dtype=np.uint8)
    return loaded


def atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def write_csv(path, rows, fields=None):
    import io
    if fields is None:
        if not rows:
            raise ValueError("Cannot infer CSV schema from empty rows")
        fields = list(rows[0])
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    atomic_text(path, stream.getvalue())


def source_manifest():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.py')}


def write_metadata(path, args, config, images, source_hashes=None):
    metadata = {
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "method_name": "BRWM — Bidirectional Adaptive Weighted Median",
        "python": sys.version, "platform": platform.platform(),
        "processor": platform.processor(), "argv": sys.argv,
        "dependencies": {name: importlib.metadata.version(name)
                         for name in ("numpy", "Pillow", "scipy", "numba", "llvmlite")},
        "arguments": vars(args), "brwm_config": config,
        "source_sha256": source_hashes if source_hashes is not None else source_manifest(),
        "image_array_sha256": {name: hashlib.sha256(a.tobytes()).hexdigest()
                               for name, a in images.items()},
        "image_shapes": {name: list(a.shape) for name, a in images.items()},
        "timing": "perf_counter; JIT warmed before measurements; MDAMF Python loop; BRWM compiled kernels; excludes metrics and I/O",
        "protocol": "paired identical noisy inputs; seed 0 reserved for historical tuning; "
                    "new noise seeds do not constitute an independent image dataset",
    }
    atomic_text(path, json.dumps(metadata, indent=2, allow_nan=False) + "\n")
