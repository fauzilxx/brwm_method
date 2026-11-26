# Runtime BRWM v2

Pengukuran satu proses, JIT sudah dipanaskan, tanpa I/O/metrik. Lena 512x512, noise 90%, seed 100. Waktu bergantung perangkat.

| Metode | Median detik |
|---|---:|
| mdamf_compiled | 0.040806 |
| brwm_v2_compiled | 0.184685 |
| mdamf_historical_python | 2.162708 |

Keluaran baseline historis dan baseline terkompilasi identik piksel demi piksel.
SHA256 sumber baseline historis: `6a697158410c399529a81dd4e6b3201fdbb5e487d50f62a88cefb497b7595738`.
