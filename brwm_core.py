"""BRWM v2: bidirectional adaptive reconstruction and reliability-weighted median.

The adaptive window is triggered by ORIGINAL clean samples. This is an explicit
BRWM component, separate from baseline MDAMF's available-sample window rule.
Two independent scans are fused before alternating in-place refinement sweeps.
Only detected impulses (0/255) are changed; no clean reference enters the method.
"""
import numpy as np

from filter_kernels import refinement_sweep
from image_utils import add_salt_pepper, psnr, ssim, validate_image, validate_window
from mdamf_core import _scan

VERSION = "2.0"
DEFAULTS = dict(tau=0.5, sigma=1.5, delta=2, max_window=7,
                max_iter=3, weight_power=1.0)


def mdamf_pass(noisy, max_window=7, reverse=False, *, window_rule="available"):
    """Return (image, original-clean support fraction).

    Default exactly matches MDAMF. window_rule='original' is BRWM's adaptive
    initialization and must be reported as a separate component in ablations.
    """
    if window_rule not in ("available", "original"):
        raise ValueError("window_rule must be 'available' or 'original'")
    order = ("row_rev", "col_rev") if reverse else ("row", "col")
    return _scan(noisy, max_window, order, original_window=window_rule == "original")


def brwm(noisy, tau=0.5, sigma=1.5, delta=2, max_window=7, max_iter=3,
         weight_power=1.0, *, bidirectional=True, refinement=True,
         return_reliability=False):
    """Restore an 8-bit grayscale image without modifying the input.

    Frozen defaults are engineering choices, not fitted to evaluation images.
    max_iter counts sweeps (backward, forward, backward, ...). weight_power=0
    removes reliability weighting for the corresponding ablation.
    An all-impulse image has no reliable evidence and uses the fixed fallback.
    """
    validate_image(noisy)
    validate_window(max_window)
    if not np.isfinite(tau) or not 0 <= tau <= 1:
        raise ValueError("tau must be in [0, 1]")
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError("sigma must be positive and finite")
    if not np.isfinite(delta) or delta < 0:
        raise ValueError("delta must be non-negative and finite")
    if isinstance(max_iter, bool) or not isinstance(max_iter, (int, np.integer)) or max_iter < 0:
        raise ValueError("max_iter must be a non-negative integer")
    if not np.isfinite(weight_power) or weight_power < 0:
        raise ValueError("weight_power must be non-negative and finite")
    clean = (noisy != 0) & (noisy != 255)
    image, rel = mdamf_pass(noisy, max_window, window_rule="original")
    if bidirectional:
        back, rb = mdamf_pass(noisy, max_window, reverse=True, window_rule="original")
        total = rel + rb
        fused = image.astype(np.float64) * rel + back.astype(np.float64) * rb
        fused = np.divide(fused, total, out=(image.astype(np.float64) + back) / 2,
                          where=total > 0)
        image = np.rint(fused).astype(np.uint8)
        rel = (rel + rb) / 2
    eligible = (~clean) & (rel < tau)
    if refinement and max_iter and eligible.any():
        h, w = noisy.shape
        xp = np.pad(image.astype(np.int32), 1, mode="symmetric")
        rp = np.pad(rel, 1, mode="constant")
        dy, dx = np.mgrid[-1:2, -1:2]
        spatial = np.exp(-(dy * dy + dx * dx) / (2 * sigma * sigma))
        for step in range(max_iter):
            changed = refinement_sweep(xp, rp, clean, eligible, spatial, delta,
                                       weight_power, step % 2 == 0)
            if changed == 0:
                break
        image = xp[1:h + 1, 1:w + 1].astype(np.uint8)
        rel = rp[1:h + 1, 1:w + 1].copy()
    return (image, rel) if return_reliability else image
