"""Tuning parameter BRWM pada satu subset cepat."""
import numpy as np
from PIL import Image
from brwm_core import add_salt_pepper, brwm, psnr, ssim
from mdamf_core import mdamf

img = np.array(Image.open("images/lena_gray_512.tif").convert("L"))

configs = [
    dict(tau=0.5, sigma=1.2, delta=2),
    dict(tau=0.5, sigma=1.5, delta=2),
    dict(tau=0.7, sigma=1.2, delta=2),
    dict(tau=0.7, sigma=1.5, delta=3),
    dict(tau=0.9, sigma=1.5, delta=3),
    dict(tau=0.9, sigma=2.0, delta=2),
    dict(tau=0.99, sigma=1.5, delta=2),
]

for d in (0.5, 0.8, 0.9):
    n = add_salt_pepper(img, d, seed=0)
    base = psnr(img, mdamf(n))
    print(f"\n--- d={d}  MDAMF baseline={base:.3f}")
    best = None
    for c in configs:
        out = brwm(n, **c)
        p = psnr(img, out)
        s = ssim(img, out)
        mark = ""
        if p > base:
            mark = f"  [+{p-base:+.3f}]"
        print(f"  tau={c['tau']:<5} sigma={c['sigma']:<4} delta={c['delta']:<2} "
              f"PSNR={p:>8.3f} SSIM={s:.4f}{mark}")
        if best is None or p > best[1]:
            best = (c, p)
    print(f"  BEST: {best[0]} -> {best[1]:.3f} (delta {best[1]-base:+.3f})")
