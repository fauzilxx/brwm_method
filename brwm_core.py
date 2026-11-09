"""
BRWM: Bidirectional Reliability-Weighted Median.

Metode usulan di atas kerangka MDAMF (Aslam et al., 2023).

Tiga komponen:
  A. Pass 1 (forward) - MDAMF, tetapi setiap piksel hasil rekonstruksi
     dicatat tingkat keandalannya r in [0,1]:
        r = (jumlah piksel noise-free di window) / (ukuran window)
     Piksel yang tidak pernah disentuh bernilai r = 1.
  B. Pass 2 (backward) - scan terbalik. Hanya piksel dengan r < tau yang
     disaring ulang, memakai WEIGHTED MEDIAN dengan bobot
        w_i = r_i * exp(-d_i^2 / (2 sigma^2))
     Piksel asli tetap berbobot 1 dan tidak pernah disentuh.
  C. Guard - piksel baru diganti bila |v - x| > delta; iterasi berhenti
     saat sedikit sekali perubahan atau jumlah iterasi maksimum tercapai.

Parameter default dipilih dari hasil tuning di tune.py.
"""

from __future__ import annotations

import numpy as np


def add_salt_pepper(img: np.ndarray, density: float, seed: int | None = None) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noisy = img.copy()
    h, w = img.shape
    n = int(round(density * h * w))
    flat = rng.choice(h * w, size=n, replace=False)
    n_salt = n // 2
    noisy.flat[flat[:n_salt]] = 255
    noisy.flat[flat[n_salt:]] = 0
    return noisy


def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    """Weighted median: nilai di mana bobot kumulatif melewati setengah total."""
    order = np.argsort(values, kind="stable")
    v = values[order]
    w = weights[order]
    total = w.sum()
    if total <= 0:
        return float(np.median(v))
    cum = np.cumsum(w)
    idx = int(np.searchsorted(cum, total / 2.0))
    idx = min(idx, len(v) - 1)
    return float(v[idx])


def mdamf_pass(noisy, max_window=7, reverse=False, weight_max=1.0,
               max_window_pass2=None):
    """Satu pass sekuensial (MDAMF). Mengembalikan (img, reliability_map).

    Bila `reverse` True, scan dilakukan dari kanan-bawah ke kiri-atas.
    Bila `weight_max` dipakai: None = MDAMF murni (tanpa bobot);
      selain itu intensity sampling biasa (tetap median, bobot tidak dipakai).
    """
    x = noisy.astype(np.int32)
    mw = max_window if max_window_pass2 is None else max_window_pass2
    p = mw // 2
    xp = np.pad(x, p, mode="symmetric")
    clean0 = (x != 0) & (x != 255)
    b = np.pad(clean0, p, mode="symmetric").astype(bool)   # asli saja sebagai trigger
    avail = b.copy()                                        # asli + rekonstruksi
    h, w = x.shape
    rel = np.ones((h, w), dtype=np.float64)

    rows = range(h - 1, -1, -1) if reverse else range(h)
    cols = range(w - 1, -1, -1) if reverse else range(w)

    for i in rows:
        for j in cols:
            if clean0[i, j]:
                continue
            pi, pj = i + p, j + p
            k = 1
            chosen = p
            while k <= p:
                if b[pi - k:pi + k + 1, pj - k:pj + k + 1].any():
                    chosen = k
                    break
                k += 1
            r0, r1 = pi - chosen, pi + chosen + 1
            c0, c1 = pj - chosen, pj + chosen + 1
            av = avail[r0:r1, c0:c1]
            vals = xp[r0:r1, c0:c1][av]
            if vals.size == 0:
                vals = xp[r0:r1, c0:c1].ravel()
            xp[pi, pj] = int(round(float(np.median(vals))))
            # keandalan = proporsi piksel asli bersih dalam window terpilih
            orig = b[r0:r1, c0:c1]
            rel[i, j] = float(orig.sum()) / float(av.size if av.size else 1)
            avail[pi, pj] = True
    out = np.clip(xp[p:p + h, p:p + w], 0, 255).astype(np.uint8)
    return out, rel


def brwm(noisy: np.ndarray, tau: float = 0.5, sigma: float = 1.2,
         delta: int = 2, max_window: int = 7, max_iter: int = 3,
         weight_power: float = 1.0) -> np.ndarray:
    """BRWM: pass forward lalu refinement backward berbobot keandalan."""
    orig_clean = (noisy != 0) & (noisy != 255)

    img, rel = mdamf_pass(noisy, max_window=max_window, reverse=False)

    h, w = noisy.shape
    for _ in range(max_iter):
        p = 1
        prev = img.copy()
        xp = np.pad(img.astype(np.int32), p, mode="symmetric")
        rp = np.pad(rel, p, mode="constant", constant_values=0.0)
        changed = 0
        for i in range(h - 1, -1, -1):
            for j in range(w - 1, -1, -1):
                if orig_clean[i, j]:
                    continue
                if rel[i, j] >= tau:
                    continue
                pi, pj = i + p, j + p
                win = xp[pi - p:pi + p + 1, pj - p:pj + p + 1]
                wr = rp[pi - p:pi + p + 1, pj - p:pj + p + 1]
                # semua tetangga non-noise (tidak 0/255) dianggap kandidat
                ok = (win != 0) & (win != 255)
                ok[p, p] = False
                if not ok.any():
                    continue
                vals = win[ok].astype(np.float64)
                rr = wr[ok].astype(np.float64)
                dy, dx = np.nonzero(ok)
                d2 = (dy - p) ** 2 + (dx - p) ** 2
                wgt = (np.clip(rr, 0.05, 1.0) ** weight_power) * \
                      np.exp(-d2 / (2.0 * sigma ** 2))
                v = _weighted_median(vals, wgt)
                v = int(round(max(0, min(255, v))))
                cur = int(img[i, j])
                if abs(v - cur) > delta:
                    img[i, j] = np.uint8(v)
                    # keandalan naik karena sekarang didukung dua sisi
                    rel[i, j] = min(1.0, rel[i, j] + 0.5 * float(np.mean(rr)))
                    changed += 1
        if changed < 0.001 * h * w:
            break
    return img


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    mse = np.mean((a - b) ** 2)
    return float("inf") if mse == 0 else 10.0 * np.log10(255.0 ** 2 / mse)


def _gauss_kernel(size=11, sigma=1.5):
    ax = np.arange(size) - size // 2
    xx, yy = np.meshgrid(ax, ax)
    k = np.exp(-(xx ** 2 + yy ** 2) / (2.0 * sigma ** 2))
    return k / k.sum()


def _filt(im, kern):
    size = kern.shape[0]
    pad = size // 2
    ip = np.pad(im, pad, mode="reflect")
    h, w = im.shape
    out = np.zeros((h, w), dtype=np.float64)
    for i in range(size):
        for j in range(size):
            out += kern[i, j] * ip[i:i + h, j:j + w]
    return out


def ssim(a: np.ndarray, b: np.ndarray, win=11, k1=0.01, k2=0.03) -> float:
    A = a.astype(np.float64)
    B = b.astype(np.float64)
    L = 255.0
    C1, C2 = (k1 * L) ** 2, (k2 * L) ** 2
    kern = _gauss_kernel(win, 1.5)
    muA, muB = _filt(A, kern), _filt(B, kern)
    muA2, muB2, muAB = muA ** 2, muB ** 2, muA * muB
    sA = _filt(A * A, kern) - muA2
    sB = _filt(B * B, kern) - muB2
    sAB = _filt(A * B, kern) - muAB
    return float(np.mean(((2 * muAB + C1) * (2 * sAB + C2)) /
                         ((muA2 + muB2 + C1) * (sA + sB + C2))))
