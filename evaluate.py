"""Paired multi-seed BRWM vs reconstructed MDAMF, with optional ablations."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import time

import numpy as np

from brwm_core import brwm, DEFAULTS, VERSION
from experiment_utils import (ROOT, IMAGES, PAPER_PSNR, check_args, load_images,
                              write_csv, write_metadata, atomic_text, source_manifest)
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


def main():
    source_hashes = source_manifest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--densities', type=float, nargs='+', default=[.1, .3, .5, .7, .8, .9, .95])
    seed_group = parser.add_mutually_exclusive_group()
    seed_group.add_argument('--seeds', type=int, nargs='+', default=list(range(100, 105)))
    seed_group.add_argument('--seed', type=int, help='compatibility: evaluate a single seed')
    parser.add_argument('--images', choices=list(IMAGES), nargs='+', default=list(IMAGES))
    parser.add_argument('--image-dir')
    parser.add_argument('--output-dir', default=str(ROOT / 'results' / 'brwm_v2'))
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
    # Compile before timing. The same accelerated scan kernel serves both methods.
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
                    reference = PAPER_PSNR.get((name, density))
                    rows.append(dict(image=name, density=density, seed=seed,
                                     method=method_name, psnr=p, ssim=s,
                                     gain_vs_mdamf=gain, ssim_gain=s-baseline_s,
                                     seconds=elapsed, paper_psnr=reference or '',
                                     gain_vs_paper=p-reference if reference is not None else '',
                                     brwm_version=VERSION))
                bp = measured['brwm'][0]
                display_gain = 0.0 if bp == baseline_p else bp - baseline_p
                print(f'{name:10} d={density:.2f} seed={seed} MDAMF={baseline_p:.3f} '
                      f'BRWM={bp:.3f} gain={display_gain:+.3f} dB', flush=True)
    summary = summarize(rows)
    if source_manifest() != source_hashes:
        raise RuntimeError('Source files changed during evaluation; outputs not replaced. Rerun on stable sources.')
    # Only replace previous files after every requested image/method succeeds.
    write_csv(output / 'details.csv', rows)
    write_csv(output / 'summary.csv', summary)
    write_metadata(output / 'metadata.json', args, DEFAULTS, images, source_hashes)
    report = ['# Evaluasi BRWM v2', '',
              f'Dijalankan: {datetime.now(timezone.utc).isoformat()}', '',
              f'Seed: {args.seeds}. Parameter tetap: `{DEFAULTS}`.', '',
              'Baseline adalah rekonstruksi MDAMF, bukan kode resmi penulis. '
              'Gambar standar ini pernah dipakai dalam pengembangan; seed baru '
              'menguji realisasi noise baru, bukan generalisasi ke dataset baru.', '',
              'SSIM: Gaussian 11x11, sigma=1.5, population covariance, rata-rata '
              'seluruh piksel dengan padding reflect. Waktu tidak termasuk JIT atau metrik.', '',
              '| Gambar | Noise | Gain PSNR mean +/- SD (dB) | Gain SSIM | Menang/N |',
              '|---|---:|---:|---:|---:|']
    for row in summary:
        if row['method'] == 'brwm':
            report.append(f"| {row['image']} | {row['density']:.0%} | "
                          f"{row['gain_vs_mdamf_mean']:+.3f} +/- {row['gain_vs_mdamf_std']:.3f} | "
                          f"{row['ssim_gain_mean']:+.4f} | {row['wins']}/{row['n']} |")
    selected = [r for r in rows if r['method'] == 'brwm']
    high = [r['gain_vs_mdamf'] for r in selected if r['density'] >= .8]
    report += ['', f"Rata-rata gain seluruh kasus: {np.mean([r['gain_vs_mdamf'] for r in selected]):+.3f} dB.",
               f"Kasus negatif: {sum(r['gain_vs_mdamf'] < 0 for r in selected)}/{len(selected)}."]
    if high:
        report.append(f'Rata-rata gain noise >=80%: {np.mean(high):+.3f} dB.')
    if args.ablations:
        report += ['', '## Ablasi', '',
                   '| Metode | Mean gain seluruh kasus (dB) | Mean gain noise >=80% (dB) |',
                   '|---|---:|---:|']
        for method in methods:
            subset = [r for r in rows if r['method'] == method]
            all_gain = np.mean([r['gain_vs_mdamf'] for r in subset])
            high_gain = [r['gain_vs_mdamf'] for r in subset if r['density'] >= .8]
            high_label = f'{np.mean(high_gain):+.3f}' if high_gain else '-'
            report.append(f'| {method} | {all_gain:+.3f} | {high_label} |')
    report += ['', 'SD dihitung antar-seed dalam setiap pasangan gambar/densitas. '
               'Rata-rata seluruh kasus bersifat deskriptif; bukan uji signifikansi '
               'atas populasi gambar. Ablasi lengkap tersedia di summary.csv bila diminta.', '']
    atomic_text(output / 'report.md', '\n'.join(report))
    print(f'Artifacts: {output}', flush=True)


if __name__ == '__main__':
    main()
