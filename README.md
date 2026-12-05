# Restorasi Salt-and-Pepper Noise dengan BRWM

Implementasi penelitian **Penyempurnaan Filter Median Terapan Termodifikasi melalui Pembobotan Keandalan dan Pemindaian Dua Arah untuk Salt-and-Pepper Noise Intensitas Tinggi**.

Proyek ini membandingkan **Bidirectional Reliability-Weighted Median (BRWM)** dengan rekonstruksi **MDAMF** berdasarkan uraian Aslam et al. (2023). Pengujian menggunakan citra grayscale 8-bit Lena, Cameraman, Peppers, dan Baboon berukuran 512 × 512 piksel, dengan metrik PSNR dan SSIM.

## Metode

BRWM melakukan restorasi melalui langkah berikut:

1. Mendeteksi piksel bernilai 0 atau 255 sebagai derau impulsif; piksel lainnya dipertahankan.
2. Menjalankan inisialisasi maju dari kiri atas ke kanan bawah. Window tumbuh dari 3 × 3 hingga 7 × 7 sampai ditemukan piksel asli yang terdeteksi bersih. Median dihitung dari sampel yang tersedia, termasuk hasil rekonstruksi sebelumnya.
3. Menghitung skor keandalan sebagai proporsi piksel asli yang terdeteksi bersih dalam window terpilih.
4. Memperbaiki piksel dengan keandalan rendah melalui pemindaian mundur dan weighted median pada window 3 × 3. Tetangga dibaca dari snapshot citra dan keandalan pada awal setiap iterasi.
5. Memperbarui nilai hanya jika perubahannya melebihi ambang pengaman. Refinement berhenti setelah maksimal tiga iterasi atau ketika jumlah piksel yang berubah kurang dari 0,1% jumlah piksel citra.

Bobot tetangga menggabungkan keandalan dan jarak spasial Gaussian:

```text
w_k = clip(r_k, 0.05, 1.0)^weight_power × exp(-d_k² / (2 × sigma²))
```

Evaluasi dan pembuatan visualisasi menggunakan `tau=0.5`, `sigma=1.5`, `delta=2`, `max_window=7`, `max_iter=3`, dan `weight_power=1.0`. Pemanggilan langsung `brwm()` memiliki nilai bawaan `sigma=1.2`; gunakan `sigma=1.5` untuk mengikuti konfigurasi evaluasi.

## Menyiapkan lingkungan

Gunakan Python 3.10 atau lebih baru dengan NumPy dan Pillow. Jalankan dari direktori utama proyek:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy Pillow
```

Implementasi menggunakan loop Python per piksel. Waktu eksekusi bergantung pada citra, densitas derau, dan perangkat yang digunakan.

## Menjalankan eksperimen

### Perbandingan BRWM dan MDAMF

Untuk mengikuti lima densitas pada CSV yang disertakan:

```powershell
.\.venv\Scripts\python.exe evaluate.py --densities 0.1 0.5 0.8 0.9 0.95 --seed 0
```

Tanpa argumen, `evaluate.py` menguji densitas 10%, 30%, 50%, 70%, 80%, 85%, 90%, dan 95%, dengan seed 0. Kedua metode menerima citra berderau yang sama. Skrip menulis ulang `results/brwm_vs_mdamf.csv` untuk satu seed yang dipilih; skrip tidak menghitung rata-rata beberapa seed secara otomatis.

### Reproduksi MDAMF dan pengujian bias arah

```powershell
.\.venv\Scripts\python.exe run_all.py --densities 0.1 0.5 0.9 --seeds 3
```

`--seeds 3` berarti tiga realisasi derau dengan seed 0, 1, dan 2. Skrip membandingkan pemindaian maju dan mundur, lalu menulis `results/reproduction.csv`, `results/order_bias.csv`, dan `results/summary.md`. Kolom `abs_diff` dihitung sebagai nilai absolut selisih rata-rata PSNR kedua arah.

### Visualisasi

```powershell
.\.venv\Scripts\python.exe generate_visuals.py
```

Skrip menggunakan seed 0 pada densitas 50% dan 90%. Hasil disimpan di `results/visuals/`, berupa citra individual dan panel berisi citra asli, citra berderau, hasil MDAMF, hasil BRWM, serta peta keandalan. Peta keandalan yang ditampilkan berasal dari tahap inisialisasi maju.

Pencarian parameter tersedia melalui `tune.py`, yang menguji beberapa konfigurasi pada Lena dengan seed 0.

## Hasil yang disertakan

[Tabel perbandingan](results/brwm_vs_mdamf.csv) memuat 20 kombinasi citra dan densitas, menggunakan seed 0 pada noise 10%, 50%, 80%, 90%, dan 95%. Nilai berikut berasal dari tabel tersebut, bukan rata-rata beberapa seed.

| Citra pada noise 90% | PSNR MDAMF (dB) | PSNR BRWM (dB) | Gain (dB) | SSIM MDAMF | SSIM BRWM |
|---|---:|---:|---:|---:|---:|
| Lena | 20.2293 | 25.4811 | +5.2519 | 0.62662 | 0.75164 |
| Cameraman | 18.9257 | 24.3334 | +5.4077 | 0.69907 | 0.81728 |
| Peppers | 18.5494 | 24.5515 | +6.0021 | 0.57214 | 0.71549 |
| Baboon | 18.4501 | 19.2837 | +0.8336 | 0.35476 | 0.43745 |

Rata-rata gain PSNR pada 20 kombinasi adalah **+2.446 dB**. Pada densitas 80%, 90%, dan 95%, rata-ratanya **+3.785 dB**. BRWM memperoleh PSNR lebih tinggi pada 19 dari 20 kombinasi; pada Peppers dengan noise 10%, gain adalah **−0.0566 dB**.

CSV juga menyimpan SSIM, waktu pemrosesan BRWM dalam detik, serta angka PSNR publikasi acuan bila tersedia. `gain_vs_mdamf` membandingkan BRWM dengan baseline yang dijalankan pada masukan identik; `gain_vs_paper` membandingkan BRWM dengan angka publikasi. Kedua perbandingan tersebut memiliki kondisi pembanding yang berbeda.

## Struktur proyek

| Lokasi | Isi |
|---|---|
| `brwm_core.py` | Inisialisasi, keandalan, refinement BRWM, noise, dan metrik |
| `mdamf_core.py` | Rekonstruksi baseline MDAMF dan pilihan arah pemindaian |
| `evaluate.py` | Evaluasi PSNR, SSIM, gain, dan waktu BRWM |
| `run_all.py` | Reproduksi baseline serta pengujian bias arah |
| `generate_visuals.py` | Pembuatan gambar perbandingan |
| `tune.py` | Pencarian parameter pada subset eksperimen |
| `images/` | Empat citra sumber |
| `results/` | CSV, laporan eksperimen, dan gambar |
| `PETA_FILE.md` | Penjelasan susunan dan hubungan kode |
| `CATATAN_REPRODUKSI.md` | Catatan rekonstruksi baseline |

## Batas interpretasi

Baseline MDAMF merupakan rekonstruksi dari teks publikasi. Kondisi data, pembangkitan derau, dan detail implementasi belum dipastikan identik dengan eksperimen penulis acuan, sehingga angka publikasi digunakan sebagai konteks.

Empat citra dan satu seed pada tabel belum cukup untuk menyimpulkan generalisasi ke seluruh jenis citra. Parameter juga pernah diuji pada Lena. Pengujian tambahan memerlukan citra terpisah dan beberapa realisasi derau.

Deteksi 0/255 dapat menganggap piksel hitam atau putih asli sebagai derau. Refinement median dapat menghaluskan tekstur rapat, dan hasil BRWM tidak selalu lebih baik pada setiap kondisi.

## Referensi

N. Aslam, M. K. Ehsan, Z. U. Rehman, M. Hanif, dan G. Mustafa. “A modified form of different applied median filter for removal of salt & pepper noise.” *Multimedia Tools and Applications*, 82, 7479–7490, 2023. DOI: `10.1007/s11042-022-13289-x`.
