import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluate import comparison_rows
from experiment_utils import source_manifest, write_csv, atomic_text

snapshot_path = ROOT / '.runtime/latest_evaluation.json'
snapshot = json.loads(snapshot_path.read_text(encoding='utf-8'))
rows = snapshot['details']
for row in rows:
    for key in ('density', 'psnr', 'ssim', 'gain_vs_mdamf', 'ssim_gain', 'seconds'):
        row[key] = float(row[key])
    row['seed'] = int(row['seed'])

images = ['Lena', 'Cameraman', 'Peppers', 'Baboon']
densities = [.1, .5, .8, .9, .95]
table = comparison_rows(rows, images, densities)
path = ROOT / 'results/brwm_vs_mdamf.csv'
write_csv(path, table)

original = subprocess.check_output(['git', 'show', '6e0d846:results/brwm_vs_mdamf.csv'], cwd=ROOT, text=True)
expected_header = original.splitlines()[0].split(',')
with path.open(encoding='utf-8', newline='') as stream:
    reader = csv.DictReader(stream)
    assert reader.fieldnames == expected_header
    actual = list(reader)
assert len(actual) == len(table) == 20
for actual_row, expected in zip(actual, table):
    assert actual_row == {k: str(v) for k, v in expected.items()}
    image, density = expected['image'], expected['density']
    for method in ('mdamf', 'brwm'):
        samples = [r for r in rows if r['image'] == image and r['density'] == density and r['method'] == method]
        assert len(samples) == 5
        for metric, precision in (('psnr', 4), ('ssim', 5)):
            mean = sum(r[metric] for r in samples) / len(samples)
            assert abs(expected[f'{method}_{metric}'] - round(mean, precision)) < 1e-10

metadata = snapshot['metadata']
metadata['table'] = dict(file='brwm_vs_mdamf.csv', format_reference='6e0d846',
                         method_labels=['MDAMF', 'BRWM'], rows=20,
                         densities=densities, seeds=[100, 101, 102, 103, 104],
                         aggregation='Arithmetic mean across five seeds; brwm_seconds also averaged',
                         rounding=dict(psnr=4, ssim=5, seconds=2))
metadata['table_export_source_sha256'] = source_manifest()
metadata['table_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
metadata['raw_evaluation_sha256'] = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
metadata['validation'] = snapshot['validation']
metadata['validation']['requested_table_header_matches_commit'] = True
metadata['validation']['requested_table_metrics_match_recomputed_results'] = True
metadata['validation'].pop('previous_results', None)
atomic_text(ROOT / 'results/metadata.json', json.dumps(metadata, indent=2) + '\n')
print('PASS: 20 rows, original 10 columns, MDAMF/BRWM, current recomputed PSNR and SSIM')
print(path.read_text(encoding='utf-8'))
