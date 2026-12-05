from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / 'evaluate.py'
source = path.read_text(encoding='utf-8')
start = source.index('    summary = summarize(rows)\n', source.index('def main():'))
end = source.index('\n\nif __name__', start)
replacement = '''    if source_manifest() != source_hashes:
        raise RuntimeError('Source files changed during evaluation; outputs not replaced. Rerun on stable sources.')
    comparison = comparison_rows(rows, args.images, args.densities)
    write_csv(output / 'brwm_vs_mdamf.csv', comparison)
    write_metadata(output / 'metadata.json', args, DEFAULTS, images, source_hashes)
    print(f"Saved: {output / 'brwm_vs_mdamf.csv'}", flush=True)
'''
path.write_text(source[:start] + replacement + source[end:], encoding='utf-8')

path = root / 'README.md'
source = path.read_text(encoding='utf-8')
start = source.index('Satu kasus mengalami')
end = source.index('## Metode', start)
source = source[:start] + '''Tabel hasil terbaru: `results/brwm_vs_mdamf.csv`, dengan format kolom yang sama
seperti commit `6e0d846` dan penamaan metode MDAMF/BRWM. Tabel memuat empat
citra pada noise 10%, 50%, 80%, 90%, dan 95% (20 baris). Setiap nilai adalah
rata-rata dari seed 100–104, termasuk `brwm_seconds`; bukan hasil seed 0 lama.
PSNR dibulatkan 4 desimal, SSIM 5 desimal, dan waktu 2 desimal.
Konfigurasi dan hash perhitungan disimpan di `results/metadata.json`.

''' + source[end:]
source = source.replace('python generate_visuals.py\n', '')
source = source.replace('- `generate_visuals.py`: panel restorasi dan peta reliabilitas.\n', '')
source = source.replace('- `results/brwm_v2/`: hasil dan visual BRWM.\n- `results/reproduction_v2/`: hasil reproduksi MDAMF terbaru.\n\n`results/HASIL.md` menyimpan hasil BRWM v1 sebagai arsip dan tidak mencerminkan\nhasil v2.\n', '- `results/brwm_vs_mdamf.csv`: tabel perbandingan MDAMF/BRWM.\n- `results/metadata.json`: konfigurasi dan bukti asal hasil perhitungan.\n')
path.write_text(source, encoding='utf-8')

path = root / 'PETA_FILE.md'
source = path.read_text(encoding='utf-8')
start = source.index('(2023), bukan implementasi resmi penulis.')
end = source.index('\n\n## Instalasi', start)
source = source[:start] + '(2023), bukan implementasi resmi penulis. Tabel hasil terbaru ada di\n`results/brwm_vs_mdamf.csv` dengan penamaan MDAMF/BRWM.' + source[end:]
source = source.replace('python generate_visuals.py\n', '')
source = source.replace('default 4 gambar, 7 densitas, 5 seed', 'default 4 gambar, 5 densitas, 5 seed')
source = source.replace('Default v2', 'Default BRWM')
source = source.replace('pengembangan v1', 'pengembangan sebelumnya')
source = source.replace('Kernel sekuensial dikompilasi dengan Numba untuk **kedua metode**.', 'BRWM memakai kernel Numba; baseline MDAMF memakai loop Python.')
source = source.replace('waktu satu proses setelah warm-up JIT, kedua metode sama-sama\n  terkompilasi.', 'waktu satu proses setelah warm-up JIT. Baseline MDAMF berupa loop Python.')
start = source.index('- `generate_visuals.py`:')
end = source.index('\n\nGambar dicari', start)
source = source[:start] + source[end:]
start = source.index('`results/brwm_v2/details.csv`')
end = source.index('\nJIT dipanaskan', start)
source = source[:start] + '''`results/brwm_vs_mdamf.csv` memakai format 10 kolom dari commit `6e0d846`:
image, density, mdamf_psnr, brwm_psnr, gain_vs_mdamf, paper_psnr,
gain_vs_paper, mdamf_ssim, brwm_ssim, brwm_seconds. Angka berasal dari hasil
perhitungan terbaru, dirata-ratakan antar-seed. Default menghasilkan 20 baris:
empat citra dan lima densitas. Metadata, parameter dan hash ada di
`results/metadata.json`. Evaluasi hanya menghasilkan satu CSV perbandingan.
''' + source[end:]
source = source.replace('| `generate_visuals.py` | Panel perbandingan dan peta reliabilitas |\n', '')
path.write_text(source, encoding='utf-8')

path = root / 'CATATAN_REPRODUKSI.md'
source = path.read_text(encoding='utf-8')
start = source.index('> Catatan historis')
end = source.index('\n\nTanggal:', start)
source = source[:start] + '''> Catatan historis (9 November 2026). Angka dan perintah di bawah mencatat
> eksperimen lama. Panduan terbaru ada di `PETA_FILE.md`; hasil perhitungan
> terbaru disimpan di `results/brwm_vs_mdamf.csv` dengan metadata di
> `results/metadata.json`.
''' + source[end:]
path.write_text(source, encoding='utf-8')
