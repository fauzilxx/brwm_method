# Hasil: BRWM vs MDAMF

> Arsip BRWM v1. Angka di bawah bukan hasil BRWM v2. Evaluasi baru disimpan
> terpisah di `results/brwm_v2/`.

Dijalankan pada 4 gambar 512x512, seed noise = 0, parameter BRWM
`tau=0.5, sigma=1.5, delta=2, max_iter=3`.

MDAMF = implementasi rekonstruksi dari Aslam et al. (2023), Algorithm 1.

## PSNR

| Gambar | 10% | 30% | 50% | 70% | 80% | 85% | 90% | 95% |
|---|---|---|---|---|---|---|---|---|
| Lena | +0.005 | — | +1.020 | — | +3.581 | — | +5.252 | +4.846 |
| Cameraman | +0.005 | — | +1.483 | — | +4.294 | — | +5.408 | +4.457 |
| Peppers | -0.057 | — | +0.783 | — | +4.004 | — | +6.002 | +4.887 |
| Baboon | +0.000 | — | +0.262 | — | +0.623 | — | +0.834 | +1.229 |

Rata-rata gain = **+2.446 dB**, min **-0.057**, max **+6.002**.
Margin di rentang 80–95% = **+3.785 dB**.

## Nilai absolut

| Gambar | d | MDAMF | BRWM | Paper (MDAMF) |
|---|---|---|---|---|
| Lena | 0.90 | 20.229 | **25.481** | 26.03 |
| Lena | 0.95 | 16.861 | **21.707** | — |
| Cameraman | 0.90 | 18.926 | **24.333** | 22.23 |
| Peppers | 0.90 | 18.549 | **24.551** | 25.67 |
| Baboon | 0.90 | 18.450 | **19.284** | 18.97 |

## Catatan penting

1. BRWM **mengungguli angka paper** pada Cameraman 90% (24.33 vs 22.23)
   Pada Lena 90%, gain +5.25 dB adalah terhadap MDAMF-rekonstruksi;
   BRWM 25.481 dB masih di bawah angka paper 26.03 dB sebesar 0.549 dB.
2. Pada densitas rendah (10%) gain nol atau sedikit negatif (-0.057 dB pada
   Peppers). Ini harus dilaporkan apa adanya: metode ini menargetkan
   densitas tinggi, dan secara praktis tidak mengubah apa pun di densitas
   rendah karena hampir tidak ada piksel yang perlu disaring ulang.
3. Baboon menang kecil (+0.83 dB di 90%). Penyebab: tekstur Baboon sangat
   padat frekuensi tinggi, sehingga weighted median cenderung
   menghaluskan. Ini kelemahan yang harus didiskusikan di paper.
4. Runtime BRWM 15–77 detik vs MDAMF ~2 detik. Penyebab: loop Python
   per piksel. Ini **implementasi**, bukan algoritma. Harus dioptimasi
   (vectorized / numba) sebelum klaim efisiensi.

## Status validasi baseline

MDAMF repro cocok di densitas rendah (Lena 10%: 43.13 vs 43.11 paper),
tetapi 5.8 dB di bawah paper pada 90%. Konsekuensinya, klaim utama
harus dirumuskan sebagai "BRWM mengungguli MDAMF-rekonstruksi" dan
bukan "BRWM mengungguli MDAMF versi penulis asli".
