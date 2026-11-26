# Evaluasi BRWM v2

Dijalankan: 2026-11-26T13:35:05.175428+00:00

Seed: [100, 101, 102, 103, 104]. Parameter tetap: `{'tau': 0.5, 'sigma': 1.5, 'delta': 2, 'max_window': 7, 'max_iter': 3, 'weight_power': 1.0}`.

Baseline adalah rekonstruksi MDAMF, bukan kode resmi penulis. Gambar standar ini pernah dipakai dalam pengembangan; seed baru menguji realisasi noise baru, bukan generalisasi ke dataset baru.

SSIM: Gaussian 11x11, sigma=1.5, population covariance, rata-rata seluruh piksel dengan padding reflect. Waktu tidak termasuk JIT atau metrik.

| Gambar | Noise | Gain PSNR mean +/- SD (dB) | Gain SSIM | Menang/N |
|---|---:|---:|---:|---:|
| Baboon | 10% | +0.060 +/- 0.014 | +0.0004 | 5/5 |
| Baboon | 30% | +0.221 +/- 0.024 | +0.0042 | 5/5 |
| Baboon | 50% | +0.411 +/- 0.005 | +0.0151 | 5/5 |
| Baboon | 70% | +0.658 +/- 0.021 | +0.0417 | 5/5 |
| Baboon | 80% | +0.789 +/- 0.033 | +0.0633 | 5/5 |
| Baboon | 90% | +0.946 +/- 0.073 | +0.0857 | 5/5 |
| Baboon | 95% | +1.684 +/- 0.079 | +0.0845 | 5/5 |
| Cameraman | 10% | +0.393 +/- 0.057 | +0.0002 | 5/5 |
| Cameraman | 30% | +1.149 +/- 0.064 | +0.0024 | 5/5 |
| Cameraman | 50% | +1.805 +/- 0.082 | +0.0112 | 5/5 |
| Cameraman | 70% | +3.240 +/- 0.107 | +0.0440 | 5/5 |
| Cameraman | 80% | +4.393 +/- 0.087 | +0.0800 | 5/5 |
| Cameraman | 90% | +6.029 +/- 0.090 | +0.1341 | 5/5 |
| Cameraman | 95% | +6.797 +/- 0.134 | +0.1559 | 5/5 |
| Lena | 10% | +0.274 +/- 0.054 | +0.0002 | 5/5 |
| Lena | 30% | +0.725 +/- 0.072 | +0.0024 | 5/5 |
| Lena | 50% | +1.297 +/- 0.077 | +0.0097 | 5/5 |
| Lena | 70% | +2.693 +/- 0.146 | +0.0361 | 5/5 |
| Lena | 80% | +3.965 +/- 0.092 | +0.0709 | 5/5 |
| Lena | 90% | +6.002 +/- 0.207 | +0.1433 | 5/5 |
| Lena | 95% | +7.328 +/- 0.231 | +0.2140 | 5/5 |
| Peppers | 10% | +0.133 +/- 0.135 | +0.0002 | 4/5 |
| Peppers | 30% | +0.349 +/- 0.141 | +0.0027 | 5/5 |
| Peppers | 50% | +1.015 +/- 0.195 | +0.0111 | 5/5 |
| Peppers | 70% | +2.669 +/- 0.236 | +0.0405 | 5/5 |
| Peppers | 80% | +4.199 +/- 0.108 | +0.0790 | 5/5 |
| Peppers | 90% | +6.660 +/- 0.191 | +0.1656 | 5/5 |
| Peppers | 95% | +7.877 +/- 0.253 | +0.2197 | 5/5 |

Rata-rata gain seluruh kasus: +2.634 dB.
Kasus negatif: 1/140.
Rata-rata gain noise >=80%: +4.722 dB.

## Ablasi

| Metode | Mean gain seluruh kasus (dB) | Mean gain noise >=80% (dB) |
|---|---:|---:|
| mdamf | +0.000 | +0.000 |
| brwm | +2.634 | +4.722 |
| adaptive_forward | +0.259 | +0.523 |
| bidirectional_fusion | +1.627 | +2.258 |
| forward_refinement | +2.406 | +4.574 |
| brwm_no_reliability_weights | +1.566 | +2.504 |

SD dihitung antar-seed dalam setiap pasangan gambar/densitas. Rata-rata seluruh kasus bersifat deskriptif; bukan uji signifikansi atas populasi gambar. Ablasi lengkap tersedia di summary.csv bila diminta.
