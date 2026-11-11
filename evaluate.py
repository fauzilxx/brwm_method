"""Evaluasi head-to-head BRWM vs MDAMF (dan varian ablasi)."""
import argparse, csv, os, time
import numpy as np
from PIL import Image

from brwm_core import add_salt_pepper, brwm, psnr, ssim, mdamf_pass
from mdamf_core import mdamf

IMAGES = {
    "Lena": "lena_gray_512.tif",
    "Cameraman": "cameraman.tif",
    "Peppers": "peppers.png",
    "Baboon": "baboon.png",
}

PAPER = {
    ("Lena", 0.1): 43.11, ("Lena", 0.5): 33.26, ("Lena", 0.9): 26.03,
    ("Cameraman", 0.1): 38.49, ("Cameraman", 0.5): 28.39, ("Cameraman", 0.9): 22.23,
    ("Peppers", 0.1): 42.72, ("Peppers", 0.5): 32.89, ("Peppers", 0.9): 25.67,
    ("Baboon", 0.1): 31.99, ("Baboon", 0.5): 23.88, ("Baboon", 0.9): 18.97,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--densities", type=float, nargs="*",
                    default=[0.10, 0.30, 0.50, 0.70, 0.80, 0.85, 0.90, 0.95])
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    os.makedirs("results", exist_ok=True)
    rows = []
    t_start = time.time()

    print(f"{'Image':<11}{'d':>6}{'MDAMF':>9}{'BRWM':>9}{'gain':>8}"
          f"{'SSIM_M':>9}{'SSIM_B':>9}{'paper':>8}{'t_B':>7}")
    print("-" * 80)

    for name, fn in IMAGES.items():
        path = os.path.join("images", fn)
        if not os.path.exists(path):
            continue
        clean = np.array(Image.open(path).convert("L"), dtype=np.uint8)
        for d in args.densities:
            noisy = add_salt_pepper(clean, d, seed=args.seed)
            base = mdamf(noisy)
            t0 = time.time()
            out = brwm(noisy, tau=0.5, sigma=1.5, delta=2)
            dt = time.time() - t0
            pm, pb = psnr(clean, base), psnr(clean, out)
            sm, sb = ssim(clean, base), ssim(clean, out)
            ref = PAPER.get((name, round(d, 2)))
            gain_vs_mdamf = round(pb - pm, 4)
            gain_vs_paper = round(pb - ref, 4) if ref is not None else ""
            print(f"{name:<11}{d:>6.2f}{pm:>9.3f}{pb:>9.3f}{gain_vs_mdamf:>+8.3f}"
                  f"{sm:>9.4f}{sb:>9.4f}{(f'{ref:.2f}' if ref else '-'):>8}{dt:>7.1f}")
            rows.append(dict(image=name, density=round(d, 2),
                             mdamf_psnr=round(pm, 4), brwm_psnr=round(pb, 4),
                             gain_vs_mdamf=gain_vs_mdamf,
                             paper_psnr=ref if ref is not None else "",
                             gain_vs_paper=gain_vs_paper,
                             mdamf_ssim=round(sm, 5), brwm_ssim=round(sb, 5),
                             brwm_seconds=round(dt, 2)))

    with open("results/brwm_vs_mdamf.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    gains = [r["gain_vs_mdamf"] for r in rows]
    print(f"\nRata-rata gain vs MDAMF = {np.mean(gains):+.3f} dB | "
          f"min {np.min(gains):+.3f} | max {np.max(gains):+.3f}")
    print(f"Margin di 80-95% = "
          f"{np.mean([r['gain_vs_mdamf'] for r in rows if r['density'] >= 0.8]):+.3f} dB")
    print(f"Total waktu {time.time()-t_start:.0f}s -> results/brwm_vs_mdamf.csv")


if __name__ == "__main__":
    main()
