import csv
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment_utils import load_images, source_manifest

output = ROOT / 'results' / 'brwm_v2'
archive = ROOT / 'results' / 'archive' / '20261204_203237' / 'brwm_v2'

def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))

def close(a, b):
    assert math.isclose(float(a), float(b), abs_tol=1e-10, rel_tol=1e-10), (a, b)

rows = read(output / 'details.csv')
summary = read(output / 'summary.csv')
comparison = read(output / 'comparison.csv')
metadata = json.loads((output / 'metadata.json').read_text())
assert metadata['source_sha256'] == source_manifest(), 'Source changed since evaluation'
images = load_images(metadata['arguments']['images'])
for name, array in images.items():
    assert hashlib.sha256(array.tobytes()).hexdigest() == metadata['image_array_sha256'][name]

groups = defaultdict(list)
pairs = defaultdict(dict)
for row in rows:
    groups[row['image'], row['density'], row['method']].append(row)
    key = row['image'], row['density'], row['seed']
    assert row['method'] not in pairs[key], 'Duplicate experiment'
    pairs[key][row['method']] = row
    for metric in ('psnr', 'ssim', 'gain_vs_mdamf', 'ssim_gain', 'seconds'):
        assert math.isfinite(float(row[metric])), (key, metric)
    assert 0 <= float(row['ssim']) <= 1

args = metadata['arguments']
assert len(pairs) == len(images) * len(args['densities']) * len(args['seeds']) == 140
methods = {'mdamf', 'brwm', 'adaptive_forward', 'bidirectional_fusion',
           'forward_refinement', 'brwm_no_reliability_weights'}
for key, samples in pairs.items():
    assert set(samples) == methods
    for sample in samples.values():
        close(float(sample['psnr']) - float(samples['mdamf']['psnr']), sample['gain_vs_mdamf'])
        close(float(sample['ssim']) - float(samples['mdamf']['ssim']), sample['ssim_gain'])

assert len(rows) == 840 and len(summary) == 168 and len(comparison) == 28
assert len(groups) == len(summary)
for sample in summary:
    group = groups[sample['image'], sample['density'], sample['method']]
    assert len(group) == int(sample['n']) == 5
    for metric in ('psnr', 'ssim', 'gain_vs_mdamf', 'ssim_gain', 'seconds'):
        values = [float(r[metric]) for r in group]
        close(statistics.mean(values), sample[metric + '_mean'])
        close(statistics.stdev(values), sample[metric + '_std'])
    assert int(sample['wins']) == sum(float(r['gain_vs_mdamf']) > 0 for r in group)
    assert int(sample['losses']) == sum(float(r['gain_vs_mdamf']) < 0 for r in group)

indexed = {(r['image'], r['density'], r['method']): r for r in summary}
for row in comparison:
    for method in ('mdamf', 'brwm'):
        source = indexed[row['image'], row['density'], method]
        for metric in ('psnr', 'ssim'):
            for stat in ('mean', 'std'):
                close(row[f'{method}_{metric}_{stat}'], source[f'{metric}_{stat}'])
    for metric in ('gain_vs_mdamf', 'ssim_gain'):
        for stat in ('mean', 'std'):
            close(row[f'{metric}_{stat}'], indexed[row['image'], row['density'], 'brwm'][f'{metric}_{stat}'])

old = {(r['image'], r['density'], r['seed'], r['method']): r for r in read(archive / 'details.csv')}
max_delta = {metric: max(abs(float(r[metric]) - float(old[r['image'], r['density'], r['seed'], r['method']][metric]))
                         for r in rows) for metric in ('psnr', 'ssim')}
brwm = [r for r in rows if r['method'] == 'brwm']
result = dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),
              status='passed', detail_rows=len(rows), summary_rows=len(summary),
              comparison_rows=len(comparison), paired_cases=len(pairs),
              source_hashes_match=True, image_hashes_match=True,
              means_sample_std_and_paired_gains_match=True,
              previous_results=str(archive.relative_to(ROOT)),
              max_absolute_metric_change_vs_previous=max_delta,
              brwm_psnr_wins=sum(float(r['gain_vs_mdamf']) > 0 for r in brwm),
              brwm_ssim_wins=sum(float(r['ssim_gain']) > 0 for r in brwm),
              mean_psnr_gain=statistics.mean(float(r['gain_vs_mdamf']) for r in brwm),
              mean_ssim_gain=statistics.mean(float(r['ssim_gain']) for r in brwm))
(output / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
