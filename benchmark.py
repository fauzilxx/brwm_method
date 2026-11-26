"""Single-process warmed runtime measurements; optional archived Python reference."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import time

import numpy as np

from brwm_core import brwm
from experiment_utils import ROOT, load_images, write_csv, atomic_text
from image_utils import add_salt_pepper
from mdamf_core import mdamf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--reference', help='optional historical mdamf_core.py source')
    parser.add_argument('--output-dir', default=str(ROOT / 'results' / 'brwm_v2'))
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('repeats must be positive')
    methods = {'mdamf_compiled': mdamf, 'brwm_v2_compiled': brwm}
    if args.reference:
        spec = importlib.util.spec_from_file_location('historical_baseline', args.reference)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        methods['mdamf_historical_python'] = module.mdamf
    clean = load_images(['Lena'])['Lena']
    noisy = add_salt_pepper(clean, .9, 100)
    mdamf(noisy[:16, :16].copy())
    brwm(noisy[:16, :16].copy())
    baseline = mdamf(noisy)
    if args.reference:
        np.testing.assert_array_equal(module.mdamf(noisy), baseline)
    rows = []
    for repeat in range(args.repeats):
        names = list(methods)
        if repeat % 2:
            names.reverse()
        for name in names:
            start = time.perf_counter()
            methods[name](noisy)
            elapsed = time.perf_counter() - start
            rows.append(dict(method=name, image='Lena', density=.9, seed=100,
                             height=clean.shape[0], width=clean.shape[1],
                             repeat=repeat, seconds=elapsed))
            print(f'{name} repeat={repeat} seconds={elapsed:.6f}', flush=True)
    output = Path(args.output_dir)
    write_csv(output / 'runtime.csv', rows)
    lines = ['# Runtime BRWM v2', '',
             'Pengukuran satu proses, JIT sudah dipanaskan, tanpa I/O/metrik. '
             'Lena 512x512, noise 90%, seed 100. Waktu bergantung perangkat.', '',
             '| Metode | Median detik |', '|---|---:|']
    for name in methods:
        median = np.median([r['seconds'] for r in rows if r['method'] == name])
        lines.append(f'| {name} | {median:.6f} |')
    if args.reference:
        lines += ['', 'Keluaran baseline historis dan baseline terkompilasi identik piksel demi piksel.',
                  'SHA256 sumber baseline historis: `' + hashlib.sha256(Path(args.reference).read_bytes()).hexdigest() + '`.']
    atomic_text(output / 'runtime.md', '\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
