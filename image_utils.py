"""Shared validation, noise generation and metrics for every method."""
import numpy as np
from scipy.ndimage import convolve1d


def validate_image(image):
    if not isinstance(image, np.ndarray) or image.ndim != 2 or image.size == 0:
        raise ValueError("image must be a non-empty 2-D numpy array")
    if image.dtype != np.uint8:
        raise ValueError("image must have dtype uint8 (range 0..255)")
    return image


def validate_window(value):
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 3 or value % 2 == 0:
        raise ValueError("max_window must be an odd integer >= 3")


def add_salt_pepper(img, density, seed=None):
    validate_image(img)
    if not np.isfinite(density) or not 0 <= density <= 1:
        raise ValueError("density must be finite and in [0, 1]")
    rng = np.random.default_rng(seed)
    noisy = img.copy()
    n = int(round(density * img.size))
    positions = rng.choice(img.size, size=n, replace=False)
    noisy.flat[positions[:n // 2]] = 255
    noisy.flat[positions[n // 2:]] = 0
    return noisy


def _metric_pair(original, restored):
    validate_image(original)
    validate_image(restored)
    if original.shape != restored.shape:
        raise ValueError("metric images must have the same shape")
    return original.astype(np.float64), restored.astype(np.float64)


def psnr(original, restored):
    a, b = _metric_pair(original, restored)
    mse = np.mean((a - b) ** 2)
    return float("inf") if mse == 0 else float(10 * np.log10(255.0 ** 2 / mse))


def ssim(original, restored, win_size=11, k1=0.01, k2=0.03):
    """Gaussian SSIM: sigma=1.5, population covariance, full-image mean.

    scipy mirror equals numpy reflect, retaining the historical border rule.
    This is not claimed to match a paper's unspecified SSIM implementation.
    """
    a, b = _metric_pair(original, restored)
    validate_window(win_size)
    if not np.isfinite(k1) or not np.isfinite(k2) or k1 <= 0 or k2 <= 0:
        raise ValueError("SSIM constants must be finite and positive")
    axis = np.arange(win_size) - win_size // 2
    kernel = np.exp(-axis ** 2 / (2 * 1.5 ** 2))
    kernel /= kernel.sum()

    def filt(x):
        return convolve1d(convolve1d(x, kernel, axis=0, mode="mirror"),
                          kernel, axis=1, mode="mirror")

    ma, mb = filt(a), filt(b)
    va, vb = filt(a * a) - ma * ma, filt(b * b) - mb * mb
    cov = filt(a * b) - ma * mb
    c1, c2 = (k1 * 255) ** 2, (k2 * 255) ** 2
    return float(np.mean(((2 * ma * mb + c1) * (2 * cov + c2)) /
                         ((ma * ma + mb * mb + c1) * (va + vb + c2))))
