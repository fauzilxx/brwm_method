"""
Jalankan reproduksi MDAMF + uji bias arah dan tulis hasil ke CSV.

Output:
  results/reproduction.csv   - PSNR/SSIM vs densitas vs arah scan
  results/order_bias.csv     - ringkasan selisih forward vs backward
  results/summary.md         - laporan teks siap tempel

Pemakaian:
    python run_all.py
    python run_all.py --seeds 3 --densities 0.1 0.5 0.7 0.9
"""

from __future__ import annotations

import argparse
import csv
import os
import time

import numpy as np
from PIL import Image

from mdamf_core import add_salt_pepper, mdamf, psnr, ssim

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(HERE, "images")
OUT_DIR = os.path.join(HERE, "results")

IMAGES = {
    "Lena": "lena_gray_512.tif",
    "Cameraman": "cameraman.tif",
    "Peppers": "peppers.png",
    "Baboon": "baboon.png",
}

# Tabel 1 paper (PSNR) untuk validasi
PAPER_PSNR = {
    ("Lena", 0.10): 43.11, ("Lena", 0.50): 33.26, ("Lena", 0.90): 26.03,
    ("Cameraman", 0.10): 38.49, ("Cameraman", 0.50): 28.39, ("Cameraman", 0.90): 22.23,
    ("Peppers", 0.10): 42.72, ("Peppers", 0.50): 32.89, ("Peppers", 0.90): 25.67,
    ("Baboon", 0.10): 31.99, ("Baboon", 0.50): 23.88, ("Baboon", 0.90): 18.97,
}

ORDERS = {
    "forward": ("row", "col"),
    "backward": ("row_rev", "col_rev"),
}


def load_gray(path: str) -> np.ndarray:
    im = Image.open(path)
    if im.mode != "L":
        im = im.convert("L")
    return np.array(im, dtype=np.uint8)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--densities", type=float, nargs="*",
                    default=[0.10, 0.30, 0.50, 0.70, 0.80, 0.90])
    ap.add_argument("--seeds", type=int, default=1,
                    help="jumlah realisasi noise acak per densitas")
    ap.add_argument("--orders", nargs="*", default=list(ORDERS))
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []

    for name, fname in IMAGES.items():
        path = os.path.join(IMG_DIR, fname)
        if not os.path.exists(path):
            print(f"[skip] {fname} tidak ada")
            continue
        clean = load_gray(path)
        for d in args.densities:
            for seed in range(args.seeds):
                noisy = add_salt_pepper(clean, d, seed=seed)
                for oname in args.orders:
                    t0 = time.perf_counter()
                    out = mdamf(noisy, order=ORDERS[oname])
                    dt = time.perf_counter() - t0
                    rows.append({
                        "image": name,
                        "density": round(d, 2),
                        "seed": seed,
                        "order": oname,
                        "psnr": round(psnr(clean, out), 4),
                        "ssim": round(ssim(clean, out), 5),
                        "seconds": round(dt, 3),
                        "paper_psnr": PAPER_PSNR.get((name, round(d, 2)), ""),
                    })
                    r = rows[-1]
                    print(f"{name:<11}{d:>6.2f} s{seed} {oname:<9}"
                          f"PSNR={r['psnr']:>8.3f} SSIM={r['ssim']:.4f} {dt:>6.2f}s")

    # CSV detail
    detail = os.path.join(OUT_DIR, "reproduction.csv")
    with open(detail, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\n[ditulis] {detail}")

    # Ringkasan per gambar/densitas (rata-rata lintas seed)
    import collections
    agg = collections.defaultdict(list)
    for r in rows:
        agg[(r["image"], r["density"], r["order"])].append(r["psnr"])

    bias_rows = []
    for (img, d, _o) in sorted({(r["image"], r["density"], r["order"]) for r in rows}):
        pass
    pairs = sorted({(r["image"], r["density"]) for r in rows})
    for img, d in pairs:
        f = agg.get((img, d, "forward"))
        b = agg.get((img, d, "backward"))
        if f and b:
            mf, mb = float(np.mean(f)), float(np.mean(b))
            bias_rows.append({
                "image": img, "density": d,
                "psnr_forward": round(mf, 4),
                "psnr_backward": round(mb, 4),
                "abs_diff": round(abs(mf - mb), 4),
                "paper_psnr": PAPER_PSNR.get((img, d), ""),
            })

    bias_csv = os.path.join(OUT_DIR, "order_bias.csv")
    with open(bias_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(bias_rows[0].keys()))
        w.writeheader()
        w.writerows(bias_rows)
    print(f"[ditulis] {bias_csv}")

    diffs = [r["abs_diff"] for r in bias_rows]
    md = os.path.join(OUT_DIR, "summary.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write("# Ringkasan Reproduksi MDAMF\n\n")
        f.write("## Bias arah scan (forward vs backward)\n\n")
        f.write("| Image | Density | PSNR fwd | PSNR bwd | \\|diff\\| | Paper |\n")
        f.write("|---|---|---|---|---|---|\n")
        for r in bias_rows:
            f.write(f"| {r['image']} | {r['density']} | {r['psnr_forward']:.3f} | "
                    f"{r['psnr_backward']:.3f} | {r['abs_diff']:.3f} | "
                    f"{r['paper_psnr'] or '-'} |\n")
        f.write(f"\nRata-rata |diff| = **{np.mean(diffs):.3f} dB**, "
                f"maksimum = **{np.max(diffs):.3f} dB**\n")
    print(f"[ditulis] {md}")


if __name__ == "__main__":
    main()
