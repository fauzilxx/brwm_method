"""Paired multi-seed BRWM vs reconstructed MDAMF, with optional ablations."""
import argparse
from collections import defaultdict
import time

import numpy as np

from brwm_core import brwm, DEFAULTS
from experiment_utils import (ROOT, IMAGES, check_args, load_images,
                              write_csv, write_metadata, source_manifest)
from image_utils import add_salt_pepper, psnr, ssim
from mdamf_core import mdamf


def summarize(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row['image'], row['density'], row['method'])].append(row)
    summary = []
    for (image, density, method), samples in sorted(grouped.items()):
        record = dict(image=image, density=density, method=method, n=len(samples))
        for metric in ('psnr', 'ssim', 'gain_vs_mdamf', 'ssim_gain', 'seconds'):
            values = np.array([r[metric] for r in samples])
            record[metric + '_mean'] = float(values.mean())
            record[metric + '_std'] = (float(values.std(ddof=1)) if len(values) > 1 else 0.0) if np.isfinite(values).all() else ''
        record['wins'] = sum(r['gain_vs_mdamf'] > 0 for r in samples)
        record['losses'] = sum(r['gain_vs_mdamf'] < 0 for r in samples)
        summary.append(record)
    return summary


def comparison_rows(rows, image_names, densities):
    """Compare MDAMF and BRWM quality, averaged across seeds."""
    indexed = {(r['image'], r['density'], r['method']): r for r in summarize(rows)}
    result = []
    for image in image_names:
        for density in densities:
            baseline = indexed[image, density, 'mdamf']
            proposed = indexed[image, density, 'brwm']
            result.append(dict(
                image=image, density=density,
                mdamf_psnr=round(baseline['psnr_mean'], 4),
                brwm_psnr=round(proposed['psnr_mean'], 4),
                gain_vs_mdamf=round(proposed['gain_vs_mdamf_mean'], 4),
                mdamf_ssim=round(baseline['ssim_mean'], 5),
                brwm_ssim=round(proposed['ssim_mean'], 5),
                ssim_gain=round(round(proposed['ssim_mean'], 5) - round(baseline['ssim_mean'], 5), 5)))
    return result


def main():
    source_hashes = source_manifest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--densities', type=float, nargs='+', default=[.1, .5, .8, .9, .95])
    seed_group = parser.add_mutually_exclusive_group()
    seed_group.add_argument('--seeds', type=int, nargs='+', default=list(range(100, 105)))
    seed_group.add_argument('--seed', type=int, help='compatibility: evaluate a single seed')
    parser.add_argument('--images', choices=list(IMAGES), nargs='+', default=list(IMAGES))
    parser.add_argument('--image-dir')
    parser.add_argument('--output-dir', default=str(ROOT / 'results'))
    parser.add_argument('--ablations', action='store_true')
    args = parser.parse_args()
    if args.seed is not None:
        args.seeds = [args.seed]
    check_args(parser, args)
    try:
        images = load_images(args.images, args.image_dir)
    except FileNotFoundError as error:
        parser.error(str(error))
    if 0 in args.seeds:
        print('NOTE: seed 0 overlaps historical tuning; use other seeds for validation.', flush=True)
    methods = {'mdamf': mdamf, 'brwm': brwm}
    if args.ablations:
        methods.update({
            'adaptive_forward': lambda n: brwm(n, bidirectional=False, refinement=False),
            'bidirectional_fusion': lambda n: brwm(n, refinement=False),
            'forward_refinement': lambda n: brwm(n, bidirectional=False),
            'brwm_no_reliability_weights': lambda n: brwm(n, weight_power=0),
        })
    # Warm compiled BRWM kernels before timing; MDAMF retains its Python loop.
    warm = add_salt_pepper(np.full((16, 16), 100, np.uint8), .9, seed=42)
    for method in methods.values():
        method(warm)
    rows = []
    from pathlib import Path
    output = Path(args.output_dir)
    for name, clean in images.items():
        for density in args.densities:
            for seed in args.seeds:
                noisy = add_salt_pepper(clean, density, seed)
                measured = {}
                # Alternate method order to reduce systematic warm-cache bias.
                names = list(methods)
                if seed % 2:
                    names.reverse()
                for method_name in names:
                    start = time.perf_counter()
                    restored = methods[method_name](noisy)
                    elapsed = time.perf_counter() - start
                    measured[method_name] = (psnr(clean, restored), ssim(clean, restored), elapsed)
                baseline_p, baseline_s, _ = measured['mdamf']
                for method_name in methods:
                    p, s, elapsed = measured[method_name]
                    gain = 0.0 if p == baseline_p else p - baseline_p
                    rows.append(dict(image=name, density=density, seed=seed,
                                     method=method_name, psnr=p, ssim=s,
                                     gain_vs_mdamf=gain, ssim_gain=s-baseline_s,
                                     seconds=elapsed))
                bp = measured['brwm'][0]
                display_gain = 0.0 if bp == baseline_p else bp - baseline_p
                print(f'{name:10} d={density:.2f} seed={seed} MDAMF={baseline_p:.3f} '
                      f'BRWM={bp:.3f} gain={display_gain:+.3f} dB', flush=True)
    if source_manifest() != source_hashes:
        raise RuntimeError('Source files changed during evaluation; outputs not replaced. Rerun on stable sources.')
    comparison = comparison_rows(rows, args.images, args.densities)
    write_csv(output / 'brwm_vs_mdamf.csv', comparison)
    write_metadata(output / 'metadata.json', args, DEFAULTS, images, source_hashes)
    print(f"Saved: {output / 'brwm_vs_mdamf.csv'}", flush=True)


if __name__ == '__main__':
    main()
