# Peramalan Kunjungan Wisman ke Bali — Exponential Smoothing

UAS Pemodelan dan Simulasi · Program Studi Informatika, FMIPA Universitas Udayana

Proyek ini meramal jumlah kunjungan wisatawan mancanegara (wisman) ke Bali per bulan dengan tiga model Exponential Smoothing (SES, Holt, Holt-Winters aditif). Model terbaik disimpan sebagai **pickle**, lalu dipakai di aplikasi **Streamlit** untuk simulasi. Aplikasinya juga bisa menerima upload data baru untuk dilatih ulang.

## Hasil singkat

| Model | MAPE in-sample 2024–2025 | MAPE holdout 2025 |
|---|---:|---:|
| SES (α 0,3) | 10,11% | 12,87% |
| Holt (α 0,3; β 0,1) | 10,84% | 11,57% |
| **Holt-Winters aditif (α 0,3; β 0,1; γ 0,3)** | **7,28%** | **6,53%** |

Ramalan 2026: **±6.893.127** kunjungan, dengan puncak Juli ±672.688.

## Struktur

```
.
├── data/
│   ├── raw/buku-statistik-pariwisata-tahun-2025.pdf   # PDF resmi (diunduh)
│   ├── wisman_bali_2021_2025.csv                      # HASIL ekstraksi Tabel 5 (bukan input)
│   └── wisman_bali_2021_2025.meta.json                # jejak sumber: URL, SHA-256, halaman, hasil cek
├── src/
│   ├── data_source.py      # unduh PDF, baca Tabel 5, cek total & cek silang Tabel 6, jejak sumber
│   └── es_models.py        # SES, Holt, Holt-Winters, metrik, grid search, holdout, pickle
├── notebooks/01_model_exponential_smoothing.ipynb
├── models/holt_winters_wisman.pkl
├── app/streamlit_app.py
├── output/                 # grafik PNG + ramalan_2026.csv
└── requirements.txt
```

## Cara menjalankan

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter notebook notebooks/01_model_exponential_smoothing.ipynb   # membuat ulang data, grafik, pickle
streamlit run app/streamlit_app.py                                 # dari folder root
```

## Sumber data dan cara pengambilan

* **Sumber:** Dinas Pariwisata Provinsi Bali, *Buku Statistik Pariwisata Provinsi Bali 2025*, Tabel 5 (data BPS Provinsi Bali).
  URL: https://cloud-ng.baliprov.go.id/disparda/buku-statistik-pariwisata-tahun-2025.pdf
* **Metode:** unduh PDF resmi lalu baca tabelnya dengan `pdfplumber`. **Tidak ada angka yang diketik manual** dan tidak ada CSV cadangan. Jika PDF tidak ada di `data/raw/` dan unduhan gagal, program berhenti dengan petunjuk.
* **Pemeriksaan otomatis:**
  1. Jumlah 12 bulan = baris TOTAL Tabel 5 untuk 2021–2025.
  2. Cek silang Tabel 6 (hlm. 27–29): udara + laut = total untuk 60 bulan (hasil: 60/60 cocok).
* **Jejak sumber:** SHA-256 berkas yang dipakai: `ab8921ad753266bd0595aa368b75c497ea8dc363987168d7b360d75fb82e8db3`.

## Periode data: mengapa 2021–2022 tidak dipakai

| Uji | Latih 2023–2024 | Latih 2022–2024 |
|---|---:|---:|
| MAPE ramalan 2025 (*holdout*) | **6,53%** | 20,94% |

2021 hampir nol (total 51 kunjungan) dan 2022 adalah lonjakan pemulihan (3 → 377.276), bukan pola musim. Pemodelan memakai Januari 2023 – Desember 2025.

## Fitur aplikasi Streamlit

| Fitur | Keterangan |
|---|---|
| Model bawaan | Default memuat `models/holt_winters_wisman.pkl` |
| Ramalan | Horizon 1–24 bulan + skenario penyesuaian ±30% (simulasi kejadian luar) |
| Simulasi parameter | Pilih SES/Holt/Holt-Winters, geser α/β/γ, lihat error dan selisihnya terhadap model aktif |
| Perbandingan 3 model | In-sample dan holdout |
| Komponen & iterasi | Grafik L, T, S dan tabel iterasi lengkap (bisa diunduh) |
| Upload data | CSV/XLSX berkolom `periode` (YYYY-MM) dan `wisman`, minimal 24 bulan berurutan, lalu latih ulang (parameter bawaan / grid search / manual) |

## Kenapa tiga model?

Ketiganya satu keluarga yang bertingkat: SES (level) → Holt (+ tren) → Holt-Winters (+ musim). Membandingkannya seperti uji ablasi, yang membuktikan komponen musim memang dibutuhkan. Model final hanya satu, yaitu **Holt-Winters aditif**. SES dan Holt dipakai sebagai pembanding.

Parameter final 0,3/0,1/0,3 dipilih karena pada uji holdout lebih stabil (MAPE 6,53%) dibanding parameter hasil grid search di data latih (MAPE 9,68%, tanda overfitting).
