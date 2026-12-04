# BRWM: Bidirectional Adaptive Weighted Median

Implementasi BRWM untuk mengurangi derau salt-and-pepper pada citra grayscale
8-bit. BRWM menggabungkan rekonstruksi adaptif dari dua arah dengan refinement
weighted median yang memakai reliabilitas lokal.

## Hasil yang tersedia

Evaluasi BRWM membandingkan empat citra (Lena, Cameraman, Peppers, Baboon),
tujuh tingkat derau (10–95%), dan lima seed (100–104). Pada 140 pasangan
gambar/derau/seed, BRWM menghasilkan PSNR lebih tinggi dalam 139 kasus dan SSIM
lebih tinggi dalam 140 kasus. Rata-rata gain PSNR adalah **+2,63 dB**; pada
derau 80–95%, **+4,72 dB**. Nilai rata-rata ini bersifat deskriptif, bukan uji
signifikansi atas populasi gambar.

| Citra | MDAMF PSNR, derau 90% | BRWM PSNR, derau 90% | Gain |
|---|---:|---:|---:|
| Lena | 20,23 dB | 26,24 dB | +6,00 dB |
| Cameraman | 19,02 dB | 25,05 dB | +6,03 dB |
| Peppers | 18,65 dB | 25,31 dB | +6,66 dB |
| Baboon | 18,54 dB | 19,48 dB | +0,95 dB |

Tabel hasil terbaru: `results/brwm_vs_mdamf.csv`, dengan delapan kolom
perbandingan dan penamaan metode MDAMF/BRWM. Tabel memuat empat
citra pada noise 10%, 50%, 80%, 90%, dan 95% (20 baris). Setiap nilai adalah
rata-rata dari seed 100–104; bukan hasil seed 0 lama.
Kolom `ssim_gain` menggantikan waktu proses dan dihitung sebagai
`brwm_ssim - mdamf_ssim` dari nilai yang ditampilkan.
PSNR dibulatkan 4 desimal, SSIM dan selisihnya 5 desimal.
Konfigurasi dan hash perhitungan disimpan di `results/metadata.json`.

Foto hasil tiap citra dan panel comparison tersedia di
`results/brwm/visuals/` untuk noise 10%, 50%, 80%, 90%, dan 95%, seed 100.
Citra sumber berada di `images/`. Buat ulang gambar dengan
`python generate_visuals.py`.

## Metode

1. Inisialisasi BRWM memilih median pada window yang tumbuh hingga menemukan
   piksel asli yang bersih.
2. Inisialisasi dijalankan dari kiri atas dan kanan bawah. Hasil kedua arah
   digabung dengan reliabilitas awal.
3. Piksel yang kurang andal diperbaiki memakai weighted median lokal dengan
   bobot reliabilitas dan jarak spasial. Sweep berjalan selang-seling backward
   dan forward secara in-place.
4. Piksel asli yang tidak terdeteksi sebagai impuls tetap dipertahankan.

Parameter default: `tau=0.5`, `sigma=1.5`, `delta=2`, `max_window=7`,
`max_iter=3`, `weight_power=1.0`. `max_iter` menghitung sweep satu arah.
Implementasi baseline MDAMF di projek ini direkonstruksi dari uraian paper,
bukan kode resmi penulis. Detailnya serta ablasi metode dijelaskan di
[`PETA_FILE.md`](PETA_FILE.md).

## Instalasi

Disarankan Python 3.12. Buat virtual environment dan pasang dependensi yang
versinya dikunci untuk evaluasi:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Numba mengompilasi kernel saat pertama kali digunakan; kompilasi awal tidak
termasuk waktu pada benchmark.

## Menjalankan

Jalankan evaluasi default dengan lima seed:

```powershell
python evaluate.py
```

Sertakan ablasi untuk mengukur kontribusi inisialisasi dua arah dan reliabilitas:

```powershell
python evaluate.py --ablations
```

Pilih densitas, seed, atau citra tertentu:

```powershell
python evaluate.py --densities 0.8 0.9 0.95 --seeds 100 101 102 103 104
python evaluate.py --images Lena Peppers --seed 100
```

Perintah pendukung:

```powershell
python run_all.py --densities 0.1 0.5 0.9 --seeds 3
python benchmark.py --repeats 5
python -m unittest -v test_filters
```

Untuk mereproduksi benchmark terhadap kode MDAMF Python lama, sediakan salinan
referensinya ke `benchmark.py --reference PATH`. `tune.py` hanya menjalankan
pencarian pengembangan pada citra sintetis dan tidak mengubah parameter default.

## Struktur penting

- `brwm_core.py`: algoritma BRWM dan parameter default.
- `mdamf_core.py`: baseline MDAMF rekonstruksi.
- `filter_kernels.py`: kernel scan sekuensial Numba.
- `image_utils.py`: noise, validasi, PSNR, dan SSIM.
- `evaluate.py`: evaluasi berpasangan dan ablasi.
- `run_all.py`: reproduksi baseline dan bias arah scan.
- `benchmark.py`: pengukuran waktu setelah pemanasan JIT.
- `test_filters.py`: pemeriksaan regresi serta perilaku metode.
- `results/brwm_vs_mdamf.csv`: tabel perbandingan MDAMF/BRWM.
- `results/metadata.json`: konfigurasi dan bukti asal hasil perhitungan.

## Batas hasil

Empat citra standar ini pernah dipakai dalam pengembangan sebelumnya. Seed baru
menguji pola derau yang berbeda, tetapi tidak menguji generalisasi ke kumpulan
citra baru. Uji generalisasi memerlukan gambar yang tidak digunakan saat
pengembangan.

Deteksi derau menganggap piksel bernilai 0 atau 255 sebagai impuls. Karena itu,
detail hitam atau putih asli juga dapat dianggap derau. Pada derau 100%, tidak
tersedia sampel bersih yang dapat menjamin pemulihan citra. Hasil paper ditampilkan
sebagai konteks; detail data, noise, dan implementasi mungkin berbeda.
