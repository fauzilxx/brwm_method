# Catatan Reproduksi MDAMF — status dan temuan

> Catatan historis v1 (9 November 2026). Angka dan perintah di bawah mencatat
> eksperimen lama. Panduan kode terbaru ada di `PETA_FILE.md`; evaluasi BRWM v2
> disimpan di `results/brwm_v2/`, reproduksi baseline baru di
> `results/reproduction_v2/`. Baseline dipercepat dengan mempertahankan aturan
> lama; BRWM kini memakai dua inisialisasi arah dan refinement in-place.

Tanggal: 9 November 2026
Paper acuan: Aslam et al., *A modified form of different applied median filter for removal
of salt & pepper noise*, Multimedia Tools and Applications 82:7479–7490 (2023).

---

## 1. Sumber yang tersedia

| Item | Status | Keterangan |
|---|---|---|
| Kode resmi MDAMF (Aslam 2023) | **Tidak ada** | Penulis tidak mempublikasikan implementasi. Tidak ditemukan di GitHub/Papers with Code. |
| Kode resmi DAMF (Erkan 2018, karya yang dimodifikasi) | **Ada** | MATLAB Central File Exchange #65855, diunggah penulis sendiri (Uğur Erkan). Ini titik awal terbaik untuk memahami gaya implementasi keluarga filter ini. |
| Dataset | **Ada dan sudah diunduh** | Lihat bagian 3. |

URL DAMF (MathWorks):
`https://www.mathworks.com/matlabcentral/fileexchange/65855-damf-for-salt-and-pepper-noise-removal`

Catatan: File Exchange butuh akun MathWorks untuk mengunduh. Kode aslinya MATLAB,
`.m`, dan ditulis untuk MATLAB R2026b ke atas (per halaman saat ini).

---

## 2. Status reproduksi (jujur)

Implementasi Python diturunkan langsung dari definisi 2.1–2.8 dan Algorithm 1.
Dua belas variasi interpretasi sudah dicoba (window tumbuh per piksel, window fixed
per densitas, dua-fase sesuai abstrak, iterasi sampai konvergen, kandidat hanya piksel
asli vs asli+rekonstruksi).

Hasil terbaik dibandingkan Tabel 1 paper:

| Gambar | Densitas | Paper (PSNR) | Reproduksi | Selisih |
|---|---|---|---|---|
| Lena | 10% | 43.11 | **43.13** | **-0.02** (cocok) |
| Lena | 50% | 33.26 | 32.23 | -1.03 |
| Lena | 90% | 26.03 | 20.23 | **-5.80** |
| Cameraman | 10% | 38.49 | 43.84 | **+5.35** (melebihi paper) |
| Cameraman | 90% | 22.23 | 18.93 | -3.30 |
| Peppers | 90% | 25.67 | 18.55 | -7.12 |
| Baboon | 90% | 18.97 | 18.45 | -0.52 |
| Baboon | 10% | 31.99 | 31.77 | -0.22 |

Kesimpulan yang bisa dipertanggungjawabkan:

1. Pada densitas rendah (10%) implementasi **cocok sangat baik** untuk Lena (43.13 vs 43.11),
   Baboon (31.77 vs 31.99), Peppers (42.36 vs 42.72). Ini menunjukkan kerangka algoritma
   (deteksi 0/255, median dari piksel noise-free, window adaptif, update in-place) sudah benar.
2. Pada densitas tinggi (80–90%) ada jurang 3–7 dB yang **tidak bisa dijelaskan oleh
   pemilihan seed noise acak**. Uji 5 seed pada Lena 90% hanya menghasilkan rentang
   20.21–20.30 dB, sedangkan paper melaporkan 26.03 dB.
3. Ada indikasi kuat bahwa angka Tabel 1 di paper tidak sepenuhnya dapat direproduksi dari
   deskripsi metode yang mereka tulis. Bukti pendukung: Cameraman 10% paper 38.49 dB,
   sedangkan implementasi dari uraian Algorithm 1 mencapai 43.84 dB — lebih tinggi 5 dB
   dari paper. Anomali dua arah seperti ini biasa terjadi bila detail implementasi tidak
   dilaporkan (ukuran window per densitas, cara padding, definisi piksel tepi).

**Implikasi untuk penelitian:** ini bukan kegagalan yang perlu disembunyikan. Ini
temuan yang harus dilaporkan di bab metodologi: "implementasi penulis tidak tersedia,
rekonstruksi dari teks menghasilkan selisih X dB pada densitas tinggi; karena itu
perbandingan dilakukan terhadap implementasi hasil rekonstruksi yang dijalankan
pada kondisi identik". Ini praktik yang jujur dan diterima di jurnal.

---

## 3. Dataset

Sudah diunduh ke `images/`:

| File | Isi | Sumber |
|---|---|---|
| `lena_gray_512.tif` | Lena 512×512 grayscale | repo `mohammadimtiazz/standard-test-images-for-Image-Processing` |
| `cameraman.tif` | Cameraman 512×512 | sama |
| `peppers.png` | Peppers 512×512 (dikonversi ke grayscale) | sama |
| `baboon.png` | Baboon 512×512 (dikonversi ke grayscale) | sama |

Repositori sumber (raw GitHub):
`https://github.com/mohammadimtiazz/standard-test-images-for-Image-Processing`

Alternatif resmi bila ingin sitasi formal:

- **USC-SIPI Image Database** — `https://sipi.usc.edu/database/`
  Sumber asli Lena (4.2.04), Baboon (4.2.03), Peppers (4.2.07), Cameraman (4.2.05).
  Catatan: port 80 diblokir dan endpoint `download.php` mengembalikan halaman HTML,
  jadi unduhan langsung sering gagal. Pakai mirror bila ingin gambar "resmi".
- **Kodak24** — `https://r0k.us/graphics/kodak/` (sudah diuji, PNG 768×512, unduh lancar)
- **Set12 / BSD68** — umumnya diunduh lewat repo riset (mis. KAIR, SwinIR) karena
  tidak punya situs resmi mandiri.

Untuk paper ini, empat gambar dari paper asli ditambah Kodak24 sudah memadai.

---

## 4. Cara menjalankan

```bash
python run_all.py                          # default: 6 densitas, 1 seed
python run_all.py --densities 0.8 0.9 0.95 # fokus densitas tinggi
python run_all.py --seeds 5                # 5 realisasi noise, untuk rata-rata
```

Output:
- `results/reproduction.csv` — detail per gambar/densitas/seed/arah
- `results/order_bias.csv` — ringkasan forward vs backward
- `results/summary.md` — tabel siap tempel ke dokumen bimbingan

---

## 5. Temuan awal: bias arah scan

Rata-rata |PSNR(forward) − PSNR(backward)| = **0.138 dB**, maksimum **0.393 dB**
(Lena 80%).

Interpretasi yang jujur: **efeknya ada tapi kecil** pada implementasi ini. Selisih
terbesar muncul di densitas tinggi (80–90%), yang konsisten dengan hipotesis propagasi
galat searah. Namun besarnya 0.1–0.4 dB **belum cukup** untuk menjadikan bidirectional
sebagai kontribusi utama paper.

**Konsekuensi untuk arah penelitian:** jika dua pass hanya memberi tambahan ~0.3 dB,
maka kontribusi utama harus **reliability weighting**, dan bidirectional diposisikan
sebagai tahap penyempurnaan, bukan sebagai klaim utama. Ini harus disampaikan ke
pembimbing sebelum menulis lebih jauh.

---

## 6. Yang masih perlu diputuskan dengan pembimbing

1. Baseline mana yang dipakai untuk perbandingan: implementasi paper (yang tidak
   tersedia) atau rekonstruksi kita? Saran: rekonstruksi, dengan pernyataan eksplisit.
2. Apakah boleh memperluas window ke 9×9/11×11 untuk densitas >90%?
3. Apakah skala uji cukup pada 4 gambar + Kodak24, atau perlu Set12/BSD68?
