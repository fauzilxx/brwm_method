import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment_utils import load_images, source_manifest, atomic_text
from image_utils import add_salt_pepper, psnr, ssim

directory = ROOT / 'results/brwm/visuals'
metadata_path = ROOT / 'results/metadata.json'
metadata = json.loads(metadata_path.read_text())
assert hashlib.sha256((ROOT / 'results/brwm_vs_mdamf.csv').read_bytes()).hexdigest() == metadata['table_sha256']
sources = source_manifest()
for name in ('mdamf_core.py', 'brwm_core.py', 'filter_kernels.py', 'image_utils.py'):
    assert sources[name] == metadata['table_export_source_sha256'][name], name
snapshot = json.loads((ROOT / '.runtime/latest_evaluation.json').read_text(encoding='utf-8'))
expected = {(r['image'], float(r['density']), r['method']): r for r in snapshot['details'] if int(r['seed']) == 100}
images = load_images(['Lena', 'Cameraman', 'Peppers', 'Baboon'])
count = 0
for name, clean in images.items():
    for density in (.1, .5, .8, .9, .95):
        prefix = f'{name}_{round(density * 100)}pct'
        panels = [clean]
        for suffix in ('1_noisy', '2_mdamf_*dB', '3_brwm_*dB', '4_reliability_map'):
            matches = list(directory.glob(f'{prefix}_{suffix}.png'))
            assert len(matches) == 1, (prefix, suffix, matches)
            with Image.open(matches[0]) as opened:
                panels.append(np.array(opened))
            assert panels[-1].shape == clean.shape
        np.testing.assert_array_equal(panels[1], add_salt_pepper(clean, density, 100))
        for method, panel in (('mdamf', panels[2]), ('brwm', panels[3])):
            reference = expected[name, density, method]
            assert abs(psnr(clean, panel) - float(reference['psnr'])) < 1e-10
            assert abs(ssim(clean, panel) - float(reference['ssim'])) < 1e-10
        comparison = directory / f'comparison_{name}_{round(density * 100)}pct.png'
        with Image.open(comparison) as opened:
            combined = np.array(opened)
        h, w = clean.shape
        assert combined.shape == (h + 60, 5 * w + 60)
        for index, panel in enumerate(panels):
            left = 10 + index * (w + 10)
            np.testing.assert_array_equal(combined[50:50+h, left:left+w], panel)
        count += 1
assert len(list(directory.glob('*.png'))) == 100
metadata['table_export_source_sha256'] = sources
metadata['visuals'] = dict(directory='results/brwm/visuals', seed=100,
                          densities=[.1, .5, .8, .9, .95], comparisons=count,
                          individual_images=80, metrics_match_seed_100=True,
                          panels_match_individual_images=True)
atomic_text(metadata_path, json.dumps(metadata, indent=2) + '\n')
print('PASS: 20 comparisons, 80 individual images; saved pixels and metrics verified; CSV unchanged')
