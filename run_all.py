"""Reproduce MDAMF and measure paired forward/backward scan differences."""
import argparse
from collections import defaultdict
from pathlib import Path
import time

import numpy as np

from experiment_utils import ROOT, IMAGES, PAPER_PSNR, load_images, write_csv, atomic_text
from image_utils import add_salt_pepper, psnr, ssim
from mdamf_core import mdamf

ORDERS = {'forward': ('row', 'col'), 'backward': ('row_rev', 'col_rev')}


def paired_bias(rows):
    pairs = defaultdict(dict)
    for row in rows:
        pairs[(row['image'], row['density'], row['seed'])][row['order']] = row['psnr']
    groups = defaultdict(list)
    for (image, density, seed), pair in pairs.items():
        if 'forward' in pair and 'backward' in pair:
            groups[(image, density)].append((pair['forward'], pair['backward']))
    result = []
    for (image, density), samples in sorted(groups.items()):
        forward, backward = np.array(samples).T
        differences = np.subtract(forward, backward, out=np.zeros_like(forward),
                                  where=forward != backward)
        result.append(dict(image=image, density=density, seeds=len(samples),
                           psnr_forward=float(np.mean(forward)),
                           psnr_backward=float(np.mean(backward)),
                           abs_diff=float(np.mean(np.abs(differences))),
                           paper_psnr=PAPER_PSNR.get((image, density), '')))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--densities', type=float, nargs='+', default=[.1, .3, .5, .7, .8, .9])
    parser.add_argument('--seeds', type=int, default=1, help='number of seeds, starting at 0')
    parser.add_argument('--orders', nargs='+', choices=list(ORDERS), default=list(ORDERS))
    parser.add_argument('--output-dir', default=str(ROOT / 'results' / 'reproduction_v2'))
    args = parser.parse_args()
    if args.seeds <= 0 or any(not np.isfinite(d) or not 0 <= d <= 1 for d in args.densities):
        parser.error('seeds must be positive and densities finite in [0, 1]')
    try:
        images = load_images(IMAGES)
    except FileNotFoundError as error:
        parser.error(str(error))
    warm = np.full((8, 8), 100, np.uint8)
    warm[::2] = 0
    mdamf(warm)
    rows = []
    for name, clean in images.items():
        for density in args.densities:
            for seed in range(args.seeds):
                noisy = add_salt_pepper(clean, density, seed)
                for order in args.orders:
                    start = time.perf_counter()
                    restored = mdamf(noisy, order=ORDERS[order])
                    seconds = time.perf_counter() - start
                    rows.append(dict(image=name, density=density, seed=seed, order=order,
                                     psnr=psnr(clean, restored), ssim=ssim(clean, restored),
                                     seconds=seconds, paper_psnr=PAPER_PSNR.get((name, density), '')))
                    print(f'{name} {density:.2f} seed={seed} {order}: {rows[-1]["psnr"]:.3f}', flush=True)
    bias = paired_bias(rows)
    output = Path(args.output_dir)
    write_csv(output / 'reproduction.csv', rows)
    write_csv(output / 'order_bias.csv', bias,
              ['image', 'density', 'seeds', 'psnr_forward', 'psnr_backward', 'abs_diff', 'paper_psnr'])
    report = ['# Reproduksi MDAMF', '', 'Bias = mean(abs(PSNR_forward - PSNR_backward)) '
              'dari pasangan seed yang sama.', '',
              '| Gambar | Noise | PSNR forward | PSNR backward | Mean absolute difference |',
              '|---|---:|---:|---:|---:|']
    for r in bias:
        report.append(f"| {r['image']} | {r['density']:.0%} | {r['psnr_forward']:.3f} | "
                      f"{r['psnr_backward']:.3f} | {r['abs_diff']:.3f} |")
    if not bias:
        report += ['', 'Bias tidak dihitung: kedua arah harus dijalankan.']
    atomic_text(output / 'summary.md', '\n'.join(report) + '\n')


if __name__ == '__main__':
    main()
