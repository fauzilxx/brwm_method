"""Regression, sequential semantics and experiment-integrity tests."""
import ast
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

import numpy as np

from brwm_core import brwm, mdamf_pass
from experiment_utils import atomic_text, write_csv
from filter_kernels import refinement_sweep
from image_utils import add_salt_pepper, psnr, ssim
from mdamf_core import mdamf
from run_all import paired_bias


def reference_mdamf(noisy, max_window=7, reverse=False):
    """Unaccelerated historical rules, independent of the compiled kernel."""
    p = max_window // 2
    h, w = noisy.shape
    x = np.pad(noisy.astype(np.int32), p, mode='symmetric')
    available = np.pad((noisy != 0) & (noisy != 255), p, mode='symmetric')
    rows = range(h - 1, -1, -1) if reverse else range(h)
    cols = range(w - 1, -1, -1) if reverse else range(w)
    for i in rows:
        for j in cols:
            pi, pj = i + p, j + p
            if available[pi, pj]:
                continue
            median = None
            for radius in range(1, p + 1):
                window = x[pi-radius:pi+radius+1, pj-radius:pj+radius+1]
                mask = available[pi-radius:pi+radius+1, pj-radius:pj+radius+1]
                if mask.any():
                    median = np.median(window[mask])
                    break
            if median is None:
                median = np.median(x[pi-p:pi+p+1, pj-p:pj+p+1])
            x[pi, pj] = int(round(float(median)))
            available[pi, pj] = True
    return x[p:p+h, p:p+w].astype(np.uint8)


class FilterTests(unittest.TestCase):
    def test_all_sources_parse(self):
        for path in Path(__file__).parent.glob('*.py'):
            ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))

    def test_baseline_preserves_historical_results(self):
        rng = np.random.default_rng(19)
        for shape in ((1, 1), (2, 7), (19, 23)):
            clean = rng.integers(1, 255, shape, dtype=np.uint8)
            for density in (0, .1, .5, .9, 1):
                noisy = add_salt_pepper(clean, density, seed=7)
                for window in (3, 7, 9):
                    for reverse in (False, True):
                        order = ('row_rev', 'col_rev') if reverse else ('row', 'col')
                        with self.subTest(shape=shape, density=density, window=window, reverse=reverse):
                            expected = reference_mdamf(noisy, window, reverse)
                            np.testing.assert_array_equal(mdamf(noisy, window, order), expected)
                            np.testing.assert_array_equal(mdamf_pass(noisy, window, reverse)[0], expected)

    def test_original_pixels_input_and_reliability(self):
        clean = np.random.default_rng(7).integers(1, 255, (31, 29), dtype=np.uint8)
        for density in (0, .1, .9, 1):
            noisy = add_salt_pepper(clean, density, 9)
            saved = noisy.copy()
            output, reliability = brwm(noisy, return_reliability=True)
            mask = (noisy != 0) & (noisy != 255)
            np.testing.assert_array_equal(output[mask], noisy[mask])
            np.testing.assert_array_equal(noisy, saved)
            self.assertEqual(output.dtype, np.uint8)
            self.assertEqual(output.shape, noisy.shape)
            self.assertTrue(np.all((0 <= reliability) & (reliability <= 1)))
            np.testing.assert_array_equal(reliability[mask], 1)
            np.testing.assert_array_equal(output, brwm(noisy))

    def test_no_noise_and_constant_recovery(self):
        clean = np.full((32, 32), 121, np.uint8)
        np.testing.assert_array_equal(brwm(clean), clean)
        noisy = add_salt_pepper(clean, .8, 4)
        self.assertGreater(psnr(clean, brwm(noisy)), 45)

    def test_direction_changes_in_place_refinement(self):
        rng = np.random.default_rng(99)
        image = rng.integers(20, 230, (7, 9), dtype=np.int32)
        clean = np.zeros(image.shape, dtype=np.bool_)
        eligible = ~clean
        r = np.pad(np.full(image.shape, .2), 1)
        forward, backward = np.pad(image, 1), np.pad(image, 1)
        refinement_sweep(forward, r.copy(), clean, eligible, np.ones((3, 3)), 0, 1., False)
        refinement_sweep(backward, r.copy(), clean, eligible, np.ones((3, 3)), 0, 1., True)
        self.assertFalse(np.array_equal(forward, backward))

    def test_noise_is_reproducible_and_exactly_selected(self):
        clean = np.full((20, 20), 100, np.uint8)
        noisy = add_salt_pepper(clean, .3, 5)
        self.assertEqual(np.count_nonzero(noisy == 0), 60)
        self.assertEqual(np.count_nonzero(noisy == 255), 60)
        np.testing.assert_array_equal(noisy, add_salt_pepper(clean, .3, 5))

    def test_metrics_known_values_and_historical_ssim(self):
        a = np.full((16, 17), 100, np.uint8)
        b = np.full_like(a, 110)
        self.assertEqual(psnr(a, a), float('inf'))
        self.assertAlmostEqual(psnr(a, b), 10 * np.log10(255 ** 2 / 100))
        self.assertAlmostEqual(ssim(a, a), 1.)
        rng = np.random.default_rng(2)
        a = rng.integers(0, 256, (21, 19), dtype=np.uint8)
        b = rng.integers(0, 256, (21, 19), dtype=np.uint8)
        axis = np.arange(11) - 5
        xx, yy = np.meshgrid(axis, axis)
        kernel = np.exp(-(xx ** 2 + yy ** 2) / (2 * 1.5 ** 2))
        kernel /= kernel.sum()
        def old_filter(x):
            padded = np.pad(x, 5, mode='reflect')
            out = np.zeros(x.shape)
            for i in range(11):
                for j in range(11):
                    out += kernel[i, j] * padded[i:i+x.shape[0], j:j+x.shape[1]]
            return out
        aa, bb = a.astype(float), b.astype(float)
        ma, mb = old_filter(aa), old_filter(bb)
        va, vb = old_filter(aa * aa)-ma*ma, old_filter(bb*bb)-mb*mb
        cov = old_filter(aa*bb)-ma*mb
        expected = np.mean(((2*ma*mb+6.5025)*(2*cov+58.5225)) /
                           ((ma*ma+mb*mb+6.5025)*(va+vb+58.5225)))
        self.assertAlmostEqual(ssim(a, b), expected, places=12)

    def test_invalid_inputs(self):
        clean = np.full((8, 8), 100, np.uint8)
        for invalid in (clean.astype(float), np.zeros((0, 0), np.uint8), clean[..., None]):
            with self.assertRaises(ValueError):
                brwm(invalid)
        for kwargs in ({'max_window': 2}, {'max_window': 1}, {'tau': 2},
                       {'sigma': 0}, {'sigma': np.nan}, {'delta': -1},
                       {'max_iter': -1}, {'weight_power': -1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                brwm(clean, **kwargs)
        with self.assertRaises(ValueError):
            psnr(clean, clean[:2])
        for density in (-.1, 1.1, np.nan):
            with self.assertRaises(ValueError):
                add_salt_pepper(clean, density)

    def test_bias_uses_paired_absolute_differences(self):
        rows = [dict(image='test', density=.9, seed=s, order=o, psnr=p)
                for s, o, p in [(0, 'forward', 22), (0, 'backward', 20),
                                (1, 'forward', 20), (1, 'backward', 22)]]
        self.assertEqual(paired_bias(rows)[0]['abs_diff'], 2.)
        self.assertEqual(paired_bias([rows[0]]), [])

    def test_atomic_results_and_empty_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'results.csv'
            atomic_text(path, 'previous')
            with self.assertRaises(ValueError):
                write_csv(path, [])
            self.assertEqual(path.read_text(), 'previous')
            write_csv(path, [], ['image', 'density'])
            self.assertEqual(path.read_text().strip(), 'image,density')

    def test_cli_rejects_invalid_jobs_before_writing(self):
        root = Path(__file__).parent.resolve()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'output'
            for script, arguments in [('run_all.py', ['--seeds', '0']),
                                      ('run_all.py', ['--orders', 'typo']),
                                      ('evaluate.py', ['--densities']),
                                      ('evaluate.py', ['--seeds', '-1']),
                                      ('evaluate.py', ['--densities', 'nan'])]:
                result = subprocess.run([sys.executable, str(root / script),
                                         '--output-dir', str(output), *arguments],
                                        capture_output=True, text=True, cwd=directory)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
