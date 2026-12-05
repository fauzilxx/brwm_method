"""
Skrip untuk menghasilkan visualisasi perbandingan restorasi citra:
Original vs Noisy (Salt & Pepper) vs MDAMF vs BRWM vs Reliability Map.
"""
from __future__ import annotations

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from brwm_core import add_salt_pepper, brwm, psnr, ssim, mdamf_pass
from mdamf_core import mdamf

IMAGES = {
    "Lena": "lena_gray_512.tif",
    "Cameraman": "cameraman.tif",
    "Peppers": "peppers.png",
    "Baboon": "baboon.png",
}

DENSITIES = [0.90, 0.50]  # Densitas utama untuk presentasi visual ke dosen
SEED = 0


def create_side_by_side(orig: np.ndarray, noisy: np.ndarray,
                        res_m: np.ndarray, res_b: np.ndarray,
                        rel_map: np.ndarray,
                        title_info: dict) -> Image.Image:
    """Menggabungkan 5 gambar menjadi 1 strip komparasi visual yang rapi."""
    h, w = orig.shape
    pad = 10
    header_h = 40
    total_w = w * 5 + pad * 6
    total_h = h + header_h + pad * 2

    canvas = Image.new("L", (total_w, total_h), color=255)
    draw = ImageDraw.Draw(canvas)

    panels = [
        ("(a) Original (Clean)", Image.fromarray(orig)),
        (f"(b) Noisy ({int(title_info['density']*100)}%)", Image.fromarray(noisy)),
        (f"(c) MDAMF ({title_info['psnr_m']:.2f} dB)", Image.fromarray(res_m)),
        (f"(d) BRWM ({title_info['psnr_b']:.2f} dB)", Image.fromarray(res_b)),
        ("(e) Reliability Map", Image.fromarray((rel_map * 255.0).astype(np.uint8))),
    ]

    for idx, (label, img_panel) in enumerate(panels):
        x_offset = pad + idx * (w + pad)
        y_offset = header_h + pad
        canvas.paste(img_panel, (x_offset, y_offset))
        draw.text((x_offset + 5, 12), label, fill=0)

    return canvas


def main():
    out_dir = os.path.join("results", "visuals")
    os.makedirs(out_dir, exist_ok=True)

    print("Memulai pembuatan visualisasi perbandingan untuk dosen...")

    for name, fn in IMAGES.items():
        img_path = os.path.join("images", fn)
        if not os.path.exists(img_path):
            continue

        clean = np.array(Image.open(img_path).convert("L"), dtype=np.uint8)

        for d in DENSITIES:
            d_pct = int(d * 100)
            print(f"--> Memproses {name} derau {d_pct}%...")

            # 1. Generate Noisy Image
            noisy = add_salt_pepper(clean, d, seed=SEED)

            # 2. MDAMF
            base = mdamf(noisy)
            pm, sm = psnr(clean, base), ssim(clean, base)

            # 3. BRWM + Reliability Map
            # Pass forward untuk ambil reliability map
            _, rel = mdamf_pass(noisy, reverse=False)
            out = brwm(noisy, tau=0.5, sigma=1.5, delta=2)
            pb, sb = psnr(clean, out), ssim(clean, out)

            # Simpan citra individual
            prefix = f"{name}_{d_pct}pct"
            Image.fromarray(noisy).save(os.path.join(out_dir, f"{prefix}_1_noisy.png"))
            Image.fromarray(base).save(os.path.join(out_dir, f"{prefix}_2_mdamf_{pm:.2f}dB.png"))
            Image.fromarray(out).save(os.path.join(out_dir, f"{prefix}_3_brwm_{pb:.2f}dB.png"))
            Image.fromarray((rel * 255.0).astype(np.uint8)).save(
                os.path.join(out_dir, f"{prefix}_4_reliability_map.png")
            )

            # Simpan komparasi berdampingan (Grid 5 Panel)
            info = {
                "density": d,
                "psnr_m": pm,
                "psnr_b": pb,
            }
            grid_img = create_side_by_side(clean, noisy, base, out, rel, info)
            grid_filename = f"comparison_{name}_{d_pct}pct.png"
            grid_img.save(os.path.join(out_dir, grid_filename))

            gain = pb - pm
            print(f"    Selesai: MDAMF={pm:.2f} dB, BRWM={pb:.2f} dB (Gain: {gain:+.2f} dB)")
            print(f"    Tersimpan di: results/visuals/{grid_filename}")

    print("\nSemua visualisasi berhasil dibuat di folder results/visuals/!")


if __name__ == "__main__":
    main()

