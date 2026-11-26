"""Optional development search on SYNTHETIC images, separate from evaluation.

Does not modify production defaults. Do not select parameters using evaluate.py
results; use independent training images if extending this search.
"""
import argparse
from pathlib import Path

import numpy as np

from brwm_core import brwm
from experiment_utils import ROOT, write_csv
from image_utils import add_salt_pepper, psnr


def training_images(size=96):
    y, x = np.mgrid[:size, :size]
    return {
        'gradient': np.rint(30 + 180 * x / (size - 1)).astype(np.uint8),
        'edges': np.where(x + y < size, 45, 200).astype(np.uint8),
        'texture': np.rint(120 + 45 * np.sin(x / 3) * np.cos(y / 5)).astype(np.uint8),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', default=str(ROOT / 'results' / 'synthetic_tuning'))
    args = parser.parse_args()
    rows = []
    for name, clean in training_images().items():
        for density in (.1, .5, .9):
            for seed in (0, 1):
                noisy = add_salt_pepper(clean, density, seed)
                for tau in (.5, .7):
                    for sigma in (1.2, 1.5):
                        restored = brwm(noisy, tau=tau, sigma=sigma)
                        rows.append(dict(image=name, density=density, seed=seed,
                                         tau=tau, sigma=sigma, psnr=psnr(clean, restored)))
    write_csv(Path(args.output_dir) / 'training.csv', rows)
    print('Saved synthetic training scores; production defaults were not changed.')


if __name__ == '__main__':
    main()
