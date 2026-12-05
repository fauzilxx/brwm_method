# Peta File — mana yang dipakai, mana yang tidak

Diperiksa dengan grep terhadap import dan pemanggilan fungsi, bukan dari ingatan.

## Ringkasan

| File | Status | Dipakai oleh |
|---|---|---|
| `mdamf_core.py` | **INTI — dipakai** | `run_all.py`, `evaluate.py`, `tune.py` |
| `brwm_core.py` | **INTI — dipakai** | `evaluate.py`, `tune.py` |
| `evaluate.py` | **Dipakai** | menghasilkan `results/brwm_vs_mdamf.csv` |
| `run_all.py` | **Dipakai** | uji bias arah, `results/order_bias.csv` |
| `tune.py` | Opsional | tuning parameter, tidak masuk paper |
| `images/lena_gray_512.tif` | Dipakai | semua skrip |
| `images/cameraman.tif` | Dipakai | semua skrip |
| `images/peppers.png` | Dipakai | semua skrip |
| `images/baboon.png` | Dipakai | semua skrip |

## Detail penting

### `brwm_core.py` tidak mengimpor `mdamf_core`

Fungsi pass pertama ada **dua kali**:

- `mdamf_core.mdamf()` — baseline, dipakai sebagai pembanding di `evaluate.py`
- `brwm_core.mdamf_pass()` — salinan logika dengan `reverse` flag + pencatatan reliabilitas

Ini disengaja: `brwm` butuh peta reliabilitas `r` per piksel yang tidak dikembalikan
oleh `mdamf()`. Tapi konsekuensinya, **perbaikan bug harus diterapkan di dua tempat**
(lihat "bug uint8" di bawah).

### Fungsi yang terduplikasi

| Fungsi | Lokasi |
|---|---|
| `add_salt_pepper` | `mdamf_core.py` dan `brwm_core.py` — identik |
| `psnr` | `mdamf_core.py` dan `brwm_core.py` — identik |
| `ssim` | `mdamf_core.py` dan `brwm_core.py` — identik |

Boleh dibiarkan untuk sekarang, tapi sebelum submit paper sebaiknya dipindah ke
satu `metrics.py` supaya angka PSNR/SSIM dijamin dari satu implementasi.

### Parameter yang tidak terpakai

`brwm_core.mdamf_pass()` punya parameter `weight_max` yang **tidak pernah dipakai**
di badan fungsi. Sisa dari percobaan tuning. Bisa dihapus tanpa mengubah hasil.

## Rekomendasi

Untuk paper, paket yang benar-benar perlu dilampirkan:

```
mdamf_core.py      baseline
brwm_core.py       metode usulan
evaluate.py        tabel perbandingan
run_all.py         uji bias arah
images/           4 gambar
results/          CSV + HASIL.md
```

`run_reproduction.py`, `tune.py`, dan dua file `*_sipi_gray.png` tidak perlu
dilampirkan ke paper, tapi boleh disimpan untuk lampiran repositori.
