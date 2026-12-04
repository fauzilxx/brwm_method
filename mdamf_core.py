"""
Reproduksi MDAMF (Aslam et al., 2023) + uji bias arah scan.

Paper acuan:
  N. Aslam, M. K. Ehsan, Z. U. Rehman, M. Hanif, G. Mustafa,
  "A modified form of different applied median filter for removal of
   salt & pepper noise", Multimedia Tools and Applications 82:7479-7490, 2023.

Implementasi ini diturunkan dari Algorithm 1 + definisi 2.1-2.8 paper tersebut.
Tidak ada kode resmi penulis yang dipublikasikan, jadi ini rekonstruksi dari teks.

Kontrak utama yang dijaga:
  1. Deteksi noise: piksel bernilai 0 atau 255 (binary image b_ij).
  2. Rekonstruksi: median dari SEMUA piksel noise-free di window adaptif
     3x3 -> 5x5 -> 7x7 (naik ukuran bila tidak ada piksel noise-free).
  3. Update binary image + padded image setelah setiap restorasi, sehingga
     nilai hasil rekonstruksi ikut dipakai piksel berikutnya (ini inti MDAMF).
  4. Scan raster kiri->kanan, atas->bawah, satu kali jalan.

Fungsi `mdamf` menerima parameter `order` supaya bisa diuji bias arahnya:
  order=("row","col") -> scan normal
  order=("row","col_rev") -> backward
"""

from __future__ import annotations

import numpy as np

from filter_kernels import scan_kernel
from image_utils import validate_image, validate_window


def _scan(noisy, max_window=7, order=("row", "col"), original_window=False):
    """Shared BRWM initialization; preserve available/original window rules."""
    validate_image(noisy)
    validate_window(max_window)
    if len(order) != 2 or order[0] not in ("row", "row_rev") or order[1] not in ("col", "col_rev"):
        raise ValueError("invalid scan order")
    p = max_window // 2
    xp = np.pad(noisy.astype(np.int32), p, mode="symmetric")
    original = np.pad((noisy != 0) & (noisy != 255), p, mode="symmetric")
    image, reliability = scan_kernel(xp, original, original.copy(), *noisy.shape, p,
                                     order[0] == "row_rev", order[1] == "col_rev",
                                     original_window)
    return image.astype(np.uint8), reliability

def add_salt_pepper(img: np.ndarray, density: float, seed: int | None = None) -> np.ndarray:
    """Tambahkan salt & pepper noise dengan densitas total `density` (0..1).

    Setengah densitas jadi salt (255), setengah jadi pepper (0), posisi acak.
    """
    rng = np.random.default_rng(seed)
    noisy = img.copy()
    h, w = img.shape
    n = int(round(density * h * w))
    flat = rng.choice(h * w, size=n, replace=False)
    n_salt = n // 2
    noisy.flat[flat[:n_salt]] = 255
    noisy.flat[flat[n_salt:]] = 0
    return noisy


def _is_noise(x: np.ndarray) -> np.ndarray:
    return (x == 0) | (x == 255)


def _median(values: np.ndarray) -> float:
    return float(np.median(values))


def mdamf(noisy: np.ndarray, max_window: int = 7, order=("row", "col")) -> np.ndarray:
    """MDAMF sesuai Algorithm 1 (Aslam et al., 2023).

    Parameters
    ----------
    noisy : 2-D uint8 array
        Citra ber-derau (nilai 0..255).
    max_window : int
        Ukuran window maksimum (paper: 7).
    order : tuple(str, str)
        ("row","col")        -> scan kiri->kanan, atas->bawah (paper)
        ("row_rev","col")    -> bawah->atas
        ("row","col_rev")    -> kanan->kiri
        ("row_rev","col_rev")-> kanan-bawah -> kiri-atas

    Returns
    -------
    out : 2-D uint8 array
        Citra hasil restorasi.
    """
    validate_image(noisy)
    validate_window(max_window)
    if len(order) != 2 or order[0] not in ("row", "row_rev") or order[1] not in ("col", "col_rev"):
        raise ValueError("invalid scan order")
    x = noisy.astype(np.int32)

    # --- Padding simetris (definisi 2.4) ---
    p = max_window // 2
    # numpy 'symmetric' mereplikasi tepi seperti p-symmetric pad pada paper
    xp = np.pad(x, p, mode="symmetric")

    # binary image: 1 = noise-free, 0 = noise
    b = np.pad((x != 0) & (x != 255), p, mode="symmetric")

    h, w = x.shape

    rows = range(h) if order[0] == "row" else range(h - 1, -1, -1)
    cols = range(w) if order[1] == "col" else range(w - 1, -1, -1)

    for i in rows:
        for j in cols:
            pi, pj = i + p, j + p
            if b[pi, pj]:            # piksel noise-free -> tidak disentuh
                continue

            k = 1
            found = None
            while k <= p:
                r0, r1 = pi - k, pi + k + 1
                c0, c1 = pj - k, pj + k + 1
                win_b = b[r0:r1, c0:c1]
                if win_b.any():
                    mask = win_b.astype(bool)
                    vals = xp[r0:r1, c0:c1][mask]
                    found = _median(vals)
                    break
                k += 1

            if found is None:
                # tidak ada satu pun piksel bersih hingga window maximum:
                # paper tidak mendefinisikan langkah ini secara eksplisit.
                # Fallback konservatif = median seluruh window max (semua noise).
                r0, r1 = pi - p, pi + p + 1
                c0, c1 = pj - p, pj + p + 1
                found = _median(xp[r0:r1, c0:c1])

            val = int(round(found))
            val = max(0, min(255, val))
            xp[pi, pj] = val
            # update binary + image -> nilai rekonstruksi dipakai iterasi berikut
            b[pi, pj] = True

    return np.clip(xp[p:p + h, p:p + w], 0, 255).astype(np.uint8)


# ----------------------------------------------------------------------
# Metrik
# ----------------------------------------------------------------------
def psnr(original: np.ndarray, restored: np.ndarray) -> float:
    a = original.astype(np.float64)
    b = restored.astype(np.float64)
    mse = np.mean((a - b) ** 2)
    if mse == 0:
        return float("inf")
    return 10.0 * np.log10(255.0 ** 2 / mse)


def _gaussian_kernel(size: int = 11, sigma: float = 1.5) -> np.ndarray:
    ax = np.arange(size) - size // 2
    xx, yy = np.meshgrid(ax, ax)
    k = np.exp(-(xx ** 2 + yy ** 2) / (2.0 * sigma ** 2))
    return k / k.sum()


def ssim(original: np.ndarray, restored: np.ndarray,
         win_size: int = 11, k1: float = 0.01, k2: float = 0.03) -> float:
    """SSIM implementasi lokal (uniform/Gaussian window), nilai rata-rata global.

    Paper memakai C1=(k1*L)^2, C2=(k2*L)^2 dengan L=255.
    """
    a = original.astype(np.float64)
    b = restored.astype(np.float64)
    L = 255.0
    C1 = (k1 * L) ** 2
    C2 = (k2 * L) ** 2

    kern = _gaussian_kernel(win_size, 1.5)
    pad = win_size // 2

    def filt(im):
        ip = np.pad(im, pad, mode="reflect")
        h, w = im.shape
        out = np.zeros((h, w), dtype=np.float64)
        for i in range(win_size):
            for j in range(win_size):
                out += kern[i, j] * ip[i:i + h, j:j + w]
        return out

    mu_a = filt(a)
    mu_b = filt(b)
    mu_a2, mu_b2, mu_ab = mu_a ** 2, mu_b ** 2, mu_a * mu_b

    sig_a2 = filt(a * a) - mu_a2
    sig_b2 = filt(b * b) - mu_b2
    sig_ab = filt(a * b) - mu_ab

    num = (2 * mu_ab + C1) * (2 * sig_ab + C2)
    den = (mu_a2 + mu_b2 + C1) * (sig_a2 + sig_b2 + C2)
    return float(np.mean(num / den))
