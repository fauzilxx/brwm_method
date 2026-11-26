"""MDAMF reconstruction baseline; historical raster/window/fallback rules retained.

Reference: Aslam et al. (2023), Multimedia Tools and Applications 82:7479-7490.
This is a text-based reconstruction, not the authors' implementation.
"""
import numpy as np

from filter_kernels import scan_kernel
from image_utils import add_salt_pepper, psnr, ssim, validate_image, validate_window


def _scan(noisy, max_window=7, order=("row", "col"), original_window=False):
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


def mdamf(noisy, max_window=7, order=("row", "col")):
    """Sequential median; grow 3/5/.../max_window until any available sample.

    Restored samples become available immediately. Symmetric padding is a
    fixed copy of the original border, as in the historical implementation.
    If every sample is an impulse, take the unmasked window median.
    """
    return _scan(noisy, max_window, order, original_window=False)[0]
