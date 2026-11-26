# Panduan projek BRWM v2

Projek membandingkan BRWM dengan **rekonstruksi** MDAMF dari teks Aslam et al.
(2023), bukan implementasi resmi penulis. Hasil v1 di `results/*.csv` dan
`results/HASIL.md` dipertahankan sebagai arsip. Hasil v2 ada di `results/brwm_v2/`.

## Instalasi dan pengujian

Python 3.12 direkomendasikan. Pasang dependensi di virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m unittest -v test_filters
.\.venv\Scripts\python.exe evaluate.py --ablations
```

Lingkungan portabel lokal yang disiapkan pada perbaikan ini dapat dipakai dengan
`.\.runtime\python\python.exe` sebagai pengganti `python`; folder `.runtime/`
tidak disertakan dalam Git. `requirements-lock.txt` mencatat versi pengujian,
sedangkan `requirements.txt` mendefinisikan rentang dependensi.

## Metode dan optimasi

1. Baseline MDAMF mempertahankan aturan lama: median sekuensial, window tumbuh
   ketika belum ada sampel tersedia, padding simetris yang tetap, dan fallback
   median seluruh window. Sampel hasil restorasi segera tersedia. Keluaran
   dibandingkan dengan implementasi referensi independen sebelum klaim percepatan.
2. Inisialisasi BRWM memakai window yang tumbuh sampai ada **piksel asli bersih**.
   Ini komponen metode usulan yang berbeda dari aturan baseline, dan diuji dalam
   ablasi `adaptive_forward`.
3. Dua rekonstruksi independen dari arah berlawanan digabungkan. Reliabilitas
   awal adalah proporsi sampel asli bersih di window terpilih. Karena aturan
   window asli sama untuk kedua arah, kedua peta awal sama dan fusion saat ini
   setara dengan mean kedua rekonstruksi. Fusion tidak menggunakan gambar bersih.
4. Refinement weighted median 3x3 berjalan backward, forward, backward secara
   **in-place**: tetangga berikutnya melihat pembaruan citra dan reliabilitas
   sebelumnya. Mask target ditetapkan dari reliabilitas awal; piksel asli bersih
   tetap. Bobot = `max(0.05, r)^weight_power * exp(-distance^2/(2*sigma^2))`.
   Reliabilitas yang diperbarui adalah skor heuristik dukungan, bukan probabilitas
   terkalibrasi. Tetangga padding tidak dihitung sebagai bukti baru.
5. Kernel sekuensial dikompilasi dengan Numba untuk **kedua metode**. Tidak ada
   paralelisasi piksel yang mengubah ketergantungan scan. SSIM memakai konvolusi
   Gaussian terpisah SciPy, ekuivalen dengan metrik lama hingga galat float.

Parameter tetap: `tau=0.5, sigma=1.5, delta=2, max_window=7, max_iter=3,
weight_power=1`. `max_iter` menghitung sweep, bukan pasangan dua sweep. Berhenti
lebih awal hanya jika tidak ada perubahan. Default v2 tidak dipilih berdasarkan
skor evaluasi baru. Tidak ada jaminan BRWM menang pada semua gambar/noise.

## Eksperimen yang dapat direproduksi

```powershell
python evaluate.py --ablations
python evaluate.py --densities 0.8 0.9 0.95 --seeds 100 101 102 103 104
python run_all.py --densities 0.1 0.5 0.9 --seeds 3
python run_all.py --orders forward --densities 0.1
python generate_visuals.py
python benchmark.py --repeats 5
python tune.py
```

- `evaluate.py`: default 4 gambar, 7 densitas, 5 seed (100–104), parameter tetap.
  `--seed` tetap tersedia untuk satu seed. `--seeds` menerima **daftar ID seed**.
  Semua metode menerima citra noisy yang identik. `--ablations` menambahkan
  adaptive forward, fusion dua arah, refinement tanpa fusion, dan BRWM tanpa
  bobot reliabilitas (spatial weights dan reliability gate tetap dipakai).
- `run_all.py`: `--seeds` adalah **jumlah** seed mulai dari 0, untuk kompatibilitas
  dengan perintah lama. Bias dihitung sebagai rata-rata selisih absolut per
  pasangan seed, bukan selisih dua rata-rata. Satu arah tetap valid tanpa bias.
- `tune.py`: eksperimen opsional pada citra sintetis (gradient, edges, texture),
  seed 0/1. Tidak mengubah default. Jangan memilih konfigurasi dari hasil test.
- `benchmark.py`: waktu satu proses setelah warm-up JIT, kedua metode sama-sama
  terkompilasi. Opsional `--reference PATH` mengukur baseline Python historis
  dan memverifikasi kesamaan piksel. Tidak memasukkan waktu I/O atau metrik.
- `generate_visuals.py`: seed 100; menyimpan citra individual dan panel
  perbandingan dengan reliability map akhir dari pemanggilan BRWM yang sama.

Gambar dicari relatif terhadap direktori projek sehingga pemanggilan dari
direktori kerja lain didukung. Evaluasi dan reproduksi menolak input hilang atau
parameter tidak valid secara eksplisit sebelum hasil ditulis. Penulisan CSV dan
laporan memakai temporary
file dan atomic replace; ini bukan transaksi atomik untuk seluruh folder.

## Artefak evaluasi

`results/brwm_v2/details.csv` menyimpan skor, waktu, seed, metode, dan versi.
`summary.csv` berisi mean/SD antar-seed, gain PSNR/SSIM, jumlah menang dan kalah.
`report.md` menyajikan ringkasan; `metadata.json` mencatat parameter, versi paket,
SHA256 sumber serta array gambar. Catatan runtime terpisah ada di `runtime.md`
dan `runtime.csv`. Hasil reproduksi MDAMF baru ada di `results/reproduction_v2/`.

JIT dipanaskan sebelum waktu diukur. Hasil runtime dalam evaluasi kualitas
bersifat pendamping; gunakan `benchmark.py` tanpa proses eksperimen lain untuk
perbandingan waktu. Pemanggilan pertama tetap memiliki biaya kompilasi.

## Batas validasi dan klaim

Empat gambar standar ini sudah digunakan dalam pengembangan v1. Seed baru
menguji realisasi noise baru, **bukan** dataset gambar yang independen. Klaim
generalisasi membutuhkan gambar tambahan yang tidak dipakai untuk pengembangan.
Rata-rata gain seluruh kasus adalah statistik deskriptif; SD antar-seed tidak
membuktikan signifikansi terhadap populasi gambar. Laporkan seluruh kasus kalah.

Deteksi 0/255 juga menandai piksel hitam/putih asli sebagai noise. Pada korupsi
100% tidak ada bukti citra yang bisa dijamin dipulihkan; fallback deterministik
bukan keberhasilan restorasi. Nilai PSNR paper ditampilkan hanya sebagai konteks
karena data, model noise, dan detail implementasi belum dipastikan identik.

## Peta kode

| File | Tanggung jawab |
|---|---|
| `mdamf_core.py` | API baseline dan pembungkus scan bersama |
| `brwm_core.py` | Inisialisasi dua arah, fusion, konfigurasi refinement |
| `filter_kernels.py` | Kernel scan dan weighted median sekuensial Numba |
| `image_utils.py` | Validasi, noise, PSNR, SSIM bersama |
| `experiment_utils.py` | Dataset, metadata, penulisan artefak |
| `evaluate.py` | Evaluasi berpasangan dan ablasi |
| `run_all.py` | Reproduksi baseline dan pengukuran bias arah |
| `tune.py` | Pengembangan opsional pada citra sintetis |
| `benchmark.py` | Benchmark runtime setelah warm-up |
| `generate_visuals.py` | Panel perbandingan dan peta reliabilitas |
| `test_filters.py` | Regresi baseline, metrik, arah, validasi, integritas output |

`mdamf_pass()` default sekarang sama persis dengan baseline. Pemanggil yang ingin
inisialisasi adaptif BRWM harus meminta `window_rule='original'`. Parameter lama
yang tidak terpakai (`weight_max`, `max_window_pass2`) dihapus.
