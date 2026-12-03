# Peramalan Kunjungan Wisatawan Mancanegara ke Bali dengan Exponential Smoothing

> **Mata kuliah:** Pemodelan dan Simulasi — UAS Case Solving
> **Metode:** Model Runtun Waktu — Exponential Smoothing (SES, Holt, Holt-Winters)
> **Data:** Kedatangan wisman langsung ke Bali per bulan, Januari 2023 – Desember 2025 (36 bulan)
> **Sumber data:** BPS Provinsi Bali, dikompilasi dalam *Statistik Pariwisata 2025* Dinas Pariwisata Provinsi Bali (Tabel 5)

---

## Daftar Isi

1. [Ringkasan](#1-ringkasan)
2. [Identifikasi Masalah](#2-identifikasi-masalah)
3. [Data yang Digunakan](#3-data-yang-digunakan)
4. [Alur Penyelesaian](#4-alur-penyelesaian)
5. [Cara Kerja Exponential Smoothing](#5-cara-kerja-exponential-smoothing)
6. [Model 1 — Single Exponential Smoothing](#6-model-1--single-exponential-smoothing-ses)
7. [Model 2 — Holt (Double Exponential Smoothing)](#7-model-2--holt-double-exponential-smoothing)
8. [Model 3 — Holt-Winters Aditif (Triple Exponential Smoothing)](#8-model-3--holt-winters-aditif-triple-exponential-smoothing)
9. [Evaluasi Model](#9-evaluasi-model)
10. [Hasil Peramalan 2026](#10-hasil-peramalan-2026)
11. [Analisa dan Keterbatasan](#11-analisa-dan-keterbatasan)
12. [Rencana Implementasi Program](#12-rencana-implementasi-program)
13. [Daftar Pustaka](#13-daftar-pustaka)

---

## 1. Ringkasan

| Hal | Isi |
|---|---|
| Masalah | Jumlah wisman ke Bali naik-turun mengikuti musim, sehingga pemerintah, hotel, dan bandara butuh perkiraan bulanan untuk perencanaan |
| Data | 36 bulan (2023–2025), total 5,27 juta → 6,33 juta → 6,95 juta kunjungan |
| Model yang dibandingkan | SES (level), Holt (level + tren), Holt-Winters aditif (level + tren + musim) |
| Model terbaik | **Holt-Winters aditif** (α = 0,3; β = 0,1; γ = 0,3) dengan **MAPE 7,3%** |
| Ramalan 2026 | Total ≈ **6,89 juta** kunjungan; puncak Juli (≈ 673 ribu), terendah Februari (≈ 471 ribu) |

---

## 2. Identifikasi Masalah

### 2.1 Latar Belakang

Pariwisata adalah sektor utama perekonomian Bali. Jumlah wisatawan mancanegara (wisman) yang datang langsung ke Bali terus naik setelah pandemi: **5.273.258** kunjungan pada 2023, **6.333.360** pada 2024, dan **6.948.754** pada 2025.

Namun kedatangan wisman **tidak merata sepanjang tahun**. Ada pola yang berulang setiap tahun:

- **Puncak (high season):** Juli–Agustus, bertepatan dengan libur musim panas Eropa dan libur sekolah Australia.
- **Lembah (low season):** Februari–Maret dan November, saat musim hujan dan di luar periode liburan.

BPS Bali sendiri menyebut penurunan dari puncak Juli menuju Agustus–September sebagai pola musiman tahunan yang terjadi pada 2024 maupun 2025.

### 2.2 Dampak Jika Tidak Diramalkan

| Pihak | Risiko tanpa perkiraan |
|---|---|
| Hotel & vila | Kelebihan atau kekurangan staf, harga kamar tidak optimal |
| Bandara I Gusti Ngurah Rai | Antrean imigrasi panjang di bulan puncak |
| Pemerintah daerah | Anggaran promosi dan infrastruktur tidak tepat waktu |
| UMKM pariwisata | Stok dan modal kerja tidak sesuai permintaan |

### 2.3 Rumusan Masalah

1. Bagaimana pola data kunjungan wisman ke Bali periode 2023–2025 (tren dan musim)?
2. Model Exponential Smoothing mana (SES, Holt, atau Holt-Winters) yang paling akurat untuk data ini?
3. Berapa perkiraan jumlah kunjungan wisman ke Bali setiap bulan pada tahun 2026?

### 2.4 Tujuan

1. Mengidentifikasi komponen level, tren, dan musim pada data.
2. Membandingkan akurasi tiga model dengan MAE, RMSE, dan MAPE.
3. Menghasilkan ramalan bulanan Januari–Desember 2026.

### 2.5 Batasan

- Data yang dipakai hanya **kedatangan wisman langsung ke Bali** (pintu udara + laut), tidak termasuk wisatawan nusantara.
- Periode data Januari 2023 – Desember 2025. Data 2020–2022 sengaja tidak dipakai karena terdistorsi pandemi COVID-19.
- Model hanya membaca pola historis. Faktor luar (kebijakan visa, bencana, krisis global) tidak dimasukkan.

---

## 3. Data yang Digunakan

**Tabel 3.1 — Kedatangan wisman langsung ke Bali per bulan (kunjungan)**

| Bulan | 2023 | 2024 | 2025 |
|---|---:|---:|---:|
| Januari | 331.785 | 420.037 | 529.897 |
| Februari | 323.510 | 455.277 | 450.697 |
| Maret | 370.695 | 469.227 | 470.851 |
| April | 411.510 | 503.194 | 591.221 |
| Mei | 439.475 | 544.601 | 602.213 |
| Juni | 478.198 | 520.898 | 637.868 |
| Juli | 541.353 | 625.665 | 697.107 |
| Agustus | 522.141 | 616.641 | 682.866 |
| September | 508.350 | 593.909 | 635.149 |
| Oktober | 461.441 | 559.911 | 594.853 |
| November | 403.154 | 472.900 | 483.364 |
| Desember | 481.646 | 551.100 | 572.668 |
| **Total** | **5.273.258** | **6.333.360** | **6.948.754** |
| **Rata-rata** | **439.438** | **527.780** | **579.063** |

Sumber: Dinas Pariwisata Provinsi Bali, *Buku Statistik Pariwisata Provinsi Bali 2025*, Tabel 5 (data BPS Provinsi Bali).

### 3.1 Visual Data

```mermaid
xychart-beta
    title "Kunjungan Wisman ke Bali per Bulan (ribu)"
    x-axis [Jan, Feb, Mar, Apr, Mei, Jun, Jul, Agu, Sep, Okt, Nov, Des]
    y-axis "Ribu kunjungan" 300 --> 720
    line [332, 324, 371, 412, 439, 478, 541, 522, 508, 461, 403, 482]
    line [420, 455, 469, 503, 545, 521, 626, 617, 594, 560, 473, 551]
    line [530, 451, 471, 591, 602, 638, 697, 683, 635, 595, 483, 573]
```

*Garis bawah = 2023, tengah = 2024, atas = 2025.*

Versi teks (setiap █ ≈ 25 ribu kunjungan, data 2025):

```
Jan 2025 | █████████████████████              530
Feb 2025 | ██████████████████                 451   ← lembah
Mar 2025 | ███████████████████                471
Apr 2025 | ████████████████████████           591
Mei 2025 | ████████████████████████           602
Jun 2025 | ██████████████████████████         638
Jul 2025 | ████████████████████████████       697   ← puncak
Agu 2025 | ███████████████████████████        683
Sep 2025 | █████████████████████████          635
Okt 2025 | ████████████████████████           595
Nov 2025 | ███████████████████                483   ← lembah
Des 2025 | ███████████████████████            573
```

### 3.2 Yang Terlihat dari Data

| Komponen | Bukti di data | Model yang bisa menangkap |
|---|---|---|
| **Level** | Rata-rata bulanan ≈ 439 ribu (2023) | SES, Holt, Holt-Winters |
| **Tren naik** | Rata-rata naik ke 528 ribu (2024) dan 579 ribu (2025) | Holt, Holt-Winters |
| **Musim (12 bulan)** | Setiap tahun puncak di Juli, lembah di Feb dan Nov | **Hanya Holt-Winters** |

Dugaan awal: karena data punya tren dan musim, **Holt-Winters seharusnya paling akurat**. Dugaan ini dibuktikan di Bagian 9.

---

## 4. Alur Penyelesaian

```mermaid
flowchart TD
    A[Identifikasi masalah<br/>fluktuasi wisman Bali] --> B[Pengumpulan data<br/>BPS / Disparda Bali 2023-2025]
    B --> C[Eksplorasi data<br/>plot, cek tren & musim]
    C --> D1[Model 1: SES<br/>level saja]
    C --> D2[Model 2: Holt<br/>level + tren]
    C --> D3[Model 3: Holt-Winters<br/>level + tren + musim]
    D1 --> E[Hitung ramalan in-sample]
    D2 --> E
    D3 --> E
    E --> F[Evaluasi<br/>MAE, RMSE, MAPE]
    F --> G{Model terbaik?}
    G --> H[Ramal Jan-Des 2026]
    H --> I[Analisa hasil &<br/>bandingkan dengan data 2026]
```

Langkah dalam bentuk daftar:

1. **Kumpulkan data** 36 bulan dari publikasi resmi.
2. **Plot data** untuk melihat tren dan musim.
3. **Hitung manual** beberapa iterasi tiap model (untuk bab Perhitungan Matematika).
4. **Implementasi Python** untuk seluruh 36 bulan.
5. **Bandingkan error** ketiga model.
6. **Ramalkan 2026** dengan model terbaik.
7. **Analisa**: kenapa model itu menang, apa kelemahannya.

---

## 5. Cara Kerja Exponential Smoothing

### 5.1 Ide Dasar

Exponential Smoothing meramal nilai berikutnya dengan **rata-rata tertimbang dari data masa lalu**. Data paling baru diberi bobot paling besar, dan bobotnya **mengecil secara eksponensial** untuk data yang lebih lama.

Bandingkan dengan rata-rata biasa:

| Metode | Bobot data terbaru | Bobot data 4 bulan lalu |
|---|---|---|
| Rata-rata 5 bulan | 0,20 | 0,20 (sama rata) |
| Exponential Smoothing α = 0,3 | 0,30 | 0,072 (jauh lebih kecil) |

### 5.2 Kenapa Disebut "Eksponensial"?

Rumus SES: `F(t+1) = α·Y(t) + (1−α)·F(t)`

Kalau F(t) dijabarkan terus ke belakang:

```
F(t+1) = α·Y(t) + α(1−α)·Y(t−1) + α(1−α)²·Y(t−2) + α(1−α)³·Y(t−3) + ...
```

Bobot setiap data lama dikalikan `(1−α)` berulang kali → turun secara **eksponensial**.

**Tabel 5.1 — Bobot untuk α = 0,3**

| Data | Rumus bobot | Nilai bobot | Visual |
|---|---|---:|---|
| Y(t) — bulan ini | α | 0,300 | ██████████████████████████████ |
| Y(t−1) | α(1−α) | 0,210 | █████████████████████ |
| Y(t−2) | α(1−α)² | 0,147 | ███████████████ |
| Y(t−3) | α(1−α)³ | 0,103 | ██████████ |
| Y(t−4) | α(1−α)⁴ | 0,072 | ███████ |
| Y(t−5) | α(1−α)⁵ | 0,050 | █████ |

### 5.3 Arti Parameter α (alpha)

| α kecil (mis. 0,1) | α besar (mis. 0,9) |
|---|---|
| Ramalan **halus**, lambat bereaksi | Ramalan **reaktif**, cepat mengikuti data terbaru |
| Cocok untuk data stabil, banyak noise | Cocok untuk data yang cepat berubah |
| Risiko: tertinggal dari perubahan | Risiko: ikut terombang-ambing noise |

### 5.4 Tiga Tingkatan Model

```mermaid
flowchart LR
    S["SES<br/>1 komponen<br/>Level (α)"] --> H["Holt<br/>2 komponen<br/>Level (α) + Tren (β)"]
    H --> W["Holt-Winters<br/>3 komponen<br/>Level (α) + Tren (β) + Musim (γ)"]
```

Bayangkan ramalan sebagai penjumlahan komponen:

```
Ramalan = Level            (SES)
Ramalan = Level + Tren     (Holt)
Ramalan = Level + Tren + Musim   (Holt-Winters aditif)
```

- **Level (L)**: "rata-rata dasar" saat ini.
- **Tren (T)**: kenaikan/penurunan per bulan.
- **Musim (S)**: koreksi khusus untuk tiap bulan (Juli +, Februari −).

Setiap komponen diperbarui dengan prinsip yang sama: **nilai baru = bobot × informasi baru + (1 − bobot) × nilai lama**.

---

## 6. Model 1 — Single Exponential Smoothing (SES)

### 6.1 Rumus

```
F(t+1) = α·Y(t) + (1 − α)·F(t)
Inisialisasi: F(1) = Y(1)
```

Keterangan: `Y(t)` = data aktual bulan t, `F(t)` = ramalan bulan t, `α` = konstanta pemulusan (0 < α < 1).

### 6.2 Perhitungan Manual (α = 0,3)

- F(Jan 2023) = Y(Jan 2023) = **331.785**
- F(Feb 2023) = 0,3(331.785) + 0,7(331.785) = **331.785**
- F(Mar 2023) = 0,3(323.510) + 0,7(331.785) = 97.053 + 232.249,5 = **329.302,5**
- F(Apr 2023) = 0,3(370.695) + 0,7(329.302,5) = 111.208,5 + 230.511,75 = **341.720,25**
- F(Mei 2023) = 0,3(411.510) + 0,7(341.720,25) = 123.453 + 239.204,18 = **362.657,18**

**Tabel 6.1 — Iterasi SES α = 0,3 (sebagian)**

| t | Bulan | Aktual Y(t) | Ramalan F(t) | Error e = Y − F |
|---:|---|---:|---:|---:|
| 1 | Jan 2023 | 331.785 | 331.785,00 | 0,00 |
| 2 | Feb 2023 | 323.510 | 331.785,00 | −8.275,00 |
| 3 | Mar 2023 | 370.695 | 329.302,50 | 41.392,50 |
| 4 | Apr 2023 | 411.510 | 341.720,25 | 69.789,75 |
| 5 | Mei 2023 | 439.475 | 362.657,18 | 76.817,83 |
| 6 | Jun 2023 | 478.198 | 385.702,52 | 92.495,48 |
| 7 | Jul 2023 | 541.353 | 413.451,17 | 127.901,83 |
| … | … | … | … | … |
| 34 | Okt 2025 | 594.853 | 634.075,18 | −39.222,18 |
| 35 | Nov 2025 | 483.364 | 622.308,53 | −138.944,53 |
| 36 | Des 2025 | 572.668 | 580.625,17 | −7.957,17 |
| 37 | **Jan 2026** | — | **578.238,02** | — |

### 6.3 Kelemahan yang Terlihat

- Saat data naik terus (Feb → Jul 2023), error selalu **positif besar** → SES **selalu tertinggal** karena tidak mengenal tren.
- Ramalan ke depan **datar**: semua bulan 2026 = 578.238. Tidak masuk akal karena Juli pasti lebih ramai dari Februari.

---

## 7. Model 2 — Holt (Double Exponential Smoothing)

### 7.1 Rumus

```
Level : L(t) = α·Y(t) + (1 − α)·[L(t−1) + T(t−1)]
Tren  : T(t) = β·[L(t) − L(t−1)] + (1 − β)·T(t−1)
Ramalan h langkah ke depan: F(t+h) = L(t) + h·T(t)
Inisialisasi: L(1) = Y(1),  T(1) = Y(2) − Y(1)
```

### 7.2 Perhitungan Manual (α = 0,3; β = 0,1)

Inisialisasi: L(1) = 331.785; T(1) = 323.510 − 331.785 = **−8.275**

**t = 2 (Feb 2023)**
- F(2) = L(1) + T(1) = 331.785 − 8.275 = **323.510**
- L(2) = 0,3(323.510) + 0,7(323.510) = **323.510**
- T(2) = 0,1(323.510 − 331.785) + 0,9(−8.275) = −827,5 − 7.447,5 = **−8.275**

**t = 3 (Mar 2023)**
- F(3) = 323.510 − 8.275 = **315.235**
- L(3) = 0,3(370.695) + 0,7(315.235) = 111.208,5 + 220.664,5 = **331.873**
- T(3) = 0,1(331.873 − 323.510) + 0,9(−8.275) = 836,3 − 7.447,5 = **−6.611,2**

**Tabel 7.1 — Iterasi Holt (sebagian)**

| Bulan | Y(t) | F(t) | L(t) | T(t) |
|---|---:|---:|---:|---:|
| Feb 2023 | 323.510 | 323.510,00 | 323.510,00 | −8.275,00 |
| Mar 2023 | 370.695 | 315.235,00 | 331.873,00 | −6.611,20 |
| Apr 2023 | 411.510 | 325.261,80 | 351.136,26 | −4.023,75 |
| Mei 2023 | 439.475 | 347.112,51 | 374.821,25 | −1.252,88 |
| … | … | … | … | … |
| Des 2025 | 572.668 | — | 594.067,47 | 2.402,86 |

Ramalan Jan 2026 = 594.067,47 + 2.402,86 = **596.470**.

### 7.3 Kelemahan

Holt sudah bisa menangkap **tren naik**, tapi tetap **tidak mengenal musim**. Akibatnya, di bulan puncak (Juli) ramalannya terlalu rendah dan di bulan lembah (Februari, November) terlalu tinggi. Inisialisasi tren dari Feb − Jan 2023 (yang kebetulan turun) juga membuat awal ramalannya salah arah.

---

## 8. Model 3 — Holt-Winters Aditif (Triple Exponential Smoothing)

### 8.1 Rumus (panjang musim m = 12 bulan)

```
Level  : L(t) = α·[Y(t) − S(t−m)] + (1 − α)·[L(t−1) + T(t−1)]
Tren   : T(t) = β·[L(t) − L(t−1)] + (1 − β)·T(t−1)
Musim  : S(t) = γ·[Y(t) − L(t)]   + (1 − γ)·S(t−m)
Ramalan: F(t+h) = L(t) + h·T(t) + S(t − m + h)
```

Makna tiap baris:

- **Level**: data aktual dikurangi efek musimnya ("dibersihkan dari musim"), lalu dipadukan dengan perkiraan lama.
- **Tren**: perubahan level bulan ini dipadukan dengan tren lama.
- **Musim**: selisih data aktual terhadap level dipadukan dengan indeks musim bulan yang sama tahun lalu.

> **Kenapa aditif, bukan multiplikatif?** Aditif dipakai kalau besar fluktuasi musiman relatif tetap (dalam satuan kunjungan). Multiplikatif dipakai kalau fluktuasi membesar sebanding dengan level. Keduanya sudah diuji di Python: aditif MAPE 7,3%, multiplikatif 8,3%, jadi dipilih aditif.

### 8.2 Inisialisasi (dari data tahun pertama, 2023)

**Level awal:**
```
L₀ = rata-rata 2023 = 5.273.258 / 12 = 439.438,17
```

**Tren awal** (rata-rata kenaikan per bulan antara 2023 dan 2024):
```
T₀ = (rata-rata 2024 − rata-rata 2023) / 12
   = (527.780 − 439.438,17) / 12
   = 7.361,82
```

**Indeks musim awal** `S = Y(bulan 2023) − L₀`:

**Tabel 8.1 — Indeks musim awal**

| Bulan | Y 2023 | S awal = Y − 439.438,17 | Arti |
|---|---:|---:|---|
| Jan | 331.785 | −107.653,17 | di bawah rata-rata |
| Feb | 323.510 | −115.928,17 | **paling sepi** |
| Mar | 370.695 | −68.743,17 | sepi |
| Apr | 411.510 | −27.928,17 | sedikit di bawah |
| Mei | 439.475 | +36,83 | ≈ rata-rata |
| Jun | 478.198 | +38.759,83 | di atas |
| Jul | 541.353 | +101.914,83 | **paling ramai** |
| Agu | 522.141 | +82.702,83 | ramai |
| Sep | 508.350 | +68.911,83 | ramai |
| Okt | 461.441 | +22.002,83 | sedikit di atas |
| Nov | 403.154 | −36.284,17 | sepi |
| Des | 481.646 | +42.207,83 | di atas (libur akhir tahun) |

Total indeks musim aditif ≈ 0 (karena dihitung terhadap rata-rata).

### 8.3 Perhitungan Manual (α = 0,3; β = 0,1; γ = 0,3)

**Iterasi 1 — Januari 2024 (Y = 420.037)**

1. Ramalan:
   `F = L₀ + T₀ + S_Jan = 439.438,17 + 7.361,82 + (−107.653,17) = 339.146,82`
2. Error: `e = 420.037 − 339.146,82 = 80.890,18`
3. Update level:
   `L = 0,3(420.037 − (−107.653,17)) + 0,7(439.438,17 + 7.361,82)`
   `= 0,3(527.690,17) + 0,7(446.799,99) = 158.307,05 + 312.759,99 = 471.067,04`
4. Update tren:
   `T = 0,1(471.067,04 − 439.438,17) + 0,9(7.361,82) = 3.162,89 + 6.625,64 = 9.788,52`
5. Update musim Januari:
   `S_Jan = 0,3(420.037 − 471.067,04) + 0,7(−107.653,17) = −15.309,01 − 75.357,22 = −90.666,23`

**Iterasi 2 — Februari 2024 (Y = 455.277)**

1. `F = 471.067,04 + 9.788,52 + (−115.928,17) = 364.927,39`
2. `e = 455.277 − 364.927,39 = 90.349,61`
3. `L = 0,3(455.277 + 115.928,17) + 0,7(471.067,04 + 9.788,52) = 171.361,55 + 336.598,89 = 507.960,45`
4. `T = 0,1(507.960,45 − 471.067,04) + 0,9(9.788,52) = 3.689,34 + 8.809,67 = 12.499,01`
5. `S_Feb = 0,3(455.277 − 507.960,45) + 0,7(−115.928,17) = −15.805,04 − 81.149,72 = −96.954,75`

**Tabel 8.2 — Iterasi Holt-Winters (24 bulan evaluasi)**

| Bulan | Y(t) | F(t) | Error | L(t) | T(t) | S(t) |
|---|---:|---:|---:|---:|---:|---:|
| Jan 2024 | 420.037 | 339.146,82 | 80.890,18 | 471.067,04 | 9.788,52 | −90.666,23 |
| Feb 2024 | 455.277 | 364.927,40 | 90.349,60 | 507.960,45 | 12.499,01 | −96.954,75 |
| Mar 2024 | 469.227 | 451.716,29 | 17.510,71 | 525.712,67 | 13.024,33 | −65.065,92 |
| Apr 2024 | 503.194 | 510.808,84 | −7.614,84 | 536.452,55 | 12.795,89 | −29.527,28 |
| Mei 2024 | 544.601 | 549.285,28 | −4.684,28 | 547.843,16 | 12.655,36 | −946,86 |
| Jun 2024 | 520.898 | 599.258,35 | −78.360,35 | 536.990,41 | 10.304,55 | 22.304,16 |
| Jul 2024 | 625.665 | 649.209,80 | −23.544,80 | 540.231,53 | 9.598,21 | 96.970,43 |
| Agu 2024 | 616.641 | 632.532,56 | −15.891,56 | 545.062,26 | 9.121,46 | 79.365,60 |
| Sep 2024 | 593.909 | 623.095,55 | −29.186,55 | 545.427,75 | 8.245,86 | 62.782,66 |
| Okt 2024 | 559.911 | 575.676,45 | −15.765,45 | 548.943,98 | 7.772,90 | 18.692,09 |
| Nov 2024 | 472.900 | 520.432,71 | −47.532,71 | 542.457,07 | 6.346,92 | −46.266,04 |
| Des 2024 | 551.100 | 591.011,82 | −39.911,82 | 536.830,44 | 5.149,56 | 33.826,35 |
| Jan 2025 | 529.897 | 451.313,77 | 78.583,23 | 565.554,97 | 7.507,06 | −74.163,75 |
| Feb 2025 | 450.697 | 476.107,28 | −25.410,28 | 565.438,95 | 6.744,75 | −102.290,91 |
| Mar 2025 | 470.851 | 507.117,78 | −36.266,78 | 561.303,66 | 5.656,75 | −72.681,94 |
| Apr 2025 | 591.221 | 537.433,13 | 53.787,87 | 583.096,77 | 7.270,38 | −18.231,83 |
| Mei 2025 | 602.213 | 589.420,29 | 12.792,71 | 594.204,97 | 7.654,17 | 1.739,60 |
| Jun 2025 | 637.868 | 624.163,29 | 13.704,71 | 605.970,55 | 8.065,31 | 25.182,15 |
| Jul 2025 | 697.107 | 711.006,28 | −13.899,28 | 609.866,07 | 7.648,33 | 94.051,58 |
| Agu 2025 | 682.866 | 696.880,00 | −14.014,00 | 613.310,20 | 7.227,91 | 76.422,66 |
| Sep 2025 | 635.149 | 683.320,76 | −48.171,76 | 606.086,58 | 5.782,76 | 52.666,59 |
| Okt 2025 | 594.853 | 630.561,42 | −35.708,42 | 601.156,81 | 4.711,50 | 11.193,32 |
| Nov 2025 | 483.364 | 559.602,27 | −76.238,27 | 582.996,83 | 2.424,35 | −62.276,07 |
| Des 2025 | 572.668 | 619.247,53 | −46.579,53 | 571.447,32 | 1.026,97 | 24.044,65 |

Perhatikan: mulai Jul 2024, error Holt-Winters jauh lebih kecil dibanding SES dan Holt di bulan yang sama. Itu karena komponen musim sudah "belajar" bahwa Juli selalu ramai.

---

## 9. Evaluasi Model

### 9.1 Rumus Ukuran Error

```
MAE  = (1/n) Σ |Y(t) − F(t)|
RMSE = √[ (1/n) Σ (Y(t) − F(t))² ]
MAPE = (100%/n) Σ |Y(t) − F(t)| / Y(t)
```

| Ukuran | Arti |
|---|---|
| MAE | Rata-rata meleset berapa kunjungan |
| RMSE | Seperti MAE, tapi menghukum error besar lebih berat |
| MAPE | Meleset berapa persen (mudah dibandingkan antar-data) |

**Kriteria MAPE (Lewis, 1982):** < 10% sangat baik · 10–20% baik · 20–50% cukup · > 50% buruk.

### 9.2 Hasil Perbandingan

| Model | Parameter | MAE | RMSE | MAPE | Kategori |
|---|---|---:|---:|---:|---|
| SES | α = 0,3 | 56.793 | 68.580 | 10,9% | Baik |
| SES | α = 0,9 | 46.426 | 55.623 | 9,1% | Sangat baik* |
| Holt | α = 0,3; β = 0,1 | 62.238 | 74.006 | 12,2% | Baik |
| **Holt-Winters aditif** | α = 0,3; β = 0,1; γ = 0,3 | **37.767** | **45.799** | **7,3%** | **Sangat baik** |
| Holt-Winters multiplikatif | α = 0,3; β = 0,1; γ = 0,3 | 44.383 | 53.074 | 8,3% | Sangat baik |
| Holt-Winters aditif (grid search) | α = 0,6; β = 0,1; γ = 0,9 | 32.491 | 41.697 | 6,3% | Sangat baik |

\* SES α = 0,9 terlihat bagus karena pada dasarnya hanya "menyalin bulan lalu" (naive). Ramalan jangka panjangnya tetap datar, jadi tidak berguna untuk perencanaan setahun.

> **Catatan perbandingan:** SES dan Holt dievaluasi dari bulan ke-2/ke-3, sedangkan Holt-Winters dari bulan ke-13 (2023 dipakai untuk inisialisasi musim). Agar adil, error juga dihitung pada periode yang sama (Jan 2024 – Des 2025):
>
> | Model (periode 2024–2025) | MAE | RMSE | MAPE |
> |---|---:|---:|---:|
> | SES α = 0,3 | 55.942 | 69.009 | 10,1% |
> | Holt α = 0,3; β = 0,1 | 58.710 | 71.515 | 10,8% |
> | **Holt-Winters aditif** | **37.767** | **45.799** | **7,3%** |
>
> Pada periode yang sama pun Holt-Winters tetap paling akurat.

```mermaid
xychart-beta
    title "MAPE periode 2024-2025 (%) - makin kecil makin baik"
    x-axis ["SES a=0.3", "Holt", "Holt-Winters"]
    y-axis "MAPE (%)" 0 --> 14
    bar [10.1, 10.8, 7.3]
```

---

## 10. Hasil Peramalan 2026

Dengan Holt-Winters aditif (α = 0,3; β = 0,1; γ = 0,3), nilai akhir Desember 2025:
`L = 571.447,32` · `T = 1.026,97` · indeks musim = kolom S tahun 2025 di Tabel 8.2.

Rumus: `F(Des 2025 + h) = L + h·T + S(bulan yang sama 2025)`

Contoh Juli 2026 (h = 7):
```
F = 571.447,32 + 7(1.026,97) + 94.051,58 = 672.688
```

**Tabel 10.1 — Ramalan 2026**

| Bulan | h | Ramalan |
|---|---:|---:|
| Januari | 1 | 498.311 |
| Februari | 2 | 471.210 |
| Maret | 3 | 501.846 |
| April | 4 | 557.323 |
| Mei | 5 | 578.322 |
| Juni | 6 | 602.791 |
| Juli | 7 | **672.688** |
| Agustus | 8 | 656.086 |
| September | 9 | 633.357 |
| Oktober | 10 | 592.910 |
| November | 11 | 520.468 |
| Desember | 12 | 607.816 |
| **Total** | | **≈ 6.893.127** |

```mermaid
xychart-beta
    title "Aktual 2025 vs Ramalan 2026 (ribu)"
    x-axis [Jan, Feb, Mar, Apr, Mei, Jun, Jul, Agu, Sep, Okt, Nov, Des]
    y-axis "Ribu kunjungan" 400 --> 720
    line [530, 451, 471, 591, 602, 638, 697, 683, 635, 595, 483, 573]
    line [498, 471, 502, 557, 578, 603, 673, 656, 633, 593, 520, 608]
```

---

## 11. Analisa dan Keterbatasan

### 11.1 Kenapa Holt-Winters Menang

1. Data punya **tiga komponen** (level, tren, musim), dan hanya Holt-Winters yang memodelkan ketiganya.
2. SES dan Holt selalu **tertinggal di bulan puncak** dan **kebablasan di bulan lembah** karena tidak tahu bahwa Juli selalu ramai dan Februari selalu sepi.
3. Indeks musim hasil model cocok dengan kenyataan lapangan: libur musim panas Eropa/Australia (Juli–Agustus) dan libur akhir tahun (Desember).

### 11.2 Pengaruh Parameter

| Parameter | Jika dinaikkan |
|---|---|
| α | Level lebih cepat mengikuti data terbaru |
| β | Tren lebih cepat berubah arah (rawan overreact) |
| γ | Pola musim lebih cepat menyesuaikan diri dengan tahun terbaru |

Grid search memberi γ = 0,9 sebagai yang terbaik → pola musim tahun terakhir lebih relevan daripada tahun-tahun sebelumnya.

### 11.3 Keterbatasan

- **Data pendek**: hanya 3 musim (36 bulan). Satu musim habis untuk inisialisasi.
- **Tren melemah**: T turun dari ±12 ribu/bulan (awal 2024) ke ±1 ribu/bulan (akhir 2025), artinya pertumbuhan pasca-pandemi mulai melambat.
- **Faktor luar tidak masuk**: kebijakan pungutan wisman, perubahan visa, bencana (erupsi gunung), konflik global, harga tiket pesawat.
- **Validasi dengan data nyata 2026**: BPS mencatat kumulatif Januari–September 2026 masih di bawah 2025, sementara model memperkirakan 2026 sedikit di bawah 2025 juga (6,89 juta vs 6,95 juta). Perbandingan per bulan dengan data rilis BPS 2026 bisa ditambahkan di bab Analisa sebagai uji out-of-sample.

### 11.4 Rekomendasi

- Pelaku usaha menyiapkan kapasitas tambahan untuk **Juni–September** dan **Desember**.
- Promosi dan diskon difokuskan ke **Februari–Maret** dan **November**.
- Model diperbarui setiap kali data bulanan BPS baru rilis.

---

## 12. Rencana Implementasi Program

**Bahasa:** Python 3 · **Library:** `pandas`, `numpy`, `matplotlib`, `statsmodels` (untuk validasi)

**Struktur repo GitHub:**

```
uas-pemsim-wisman-bali/
├── data/
│   └── wisman_bali_2023_2025.csv
├── src/
│   ├── ses.py            # Single Exponential Smoothing (manual)
│   ├── holt.py           # Holt (manual)
│   ├── holt_winters.py   # Holt-Winters aditif (manual)
│   ├── metrics.py        # MAE, RMSE, MAPE
│   └── main.py           # jalankan semua, cetak tabel, simpan grafik
├── output/
│   ├── grafik_data.png
│   ├── grafik_perbandingan.png
│   └── ramalan_2026.csv
├── notebook.ipynb        # versi interaktif + validasi statsmodels
└── README.md
```

**Langkah program:**

1. Baca CSV → array 36 nilai.
2. Fungsi manual untuk SES, Holt, Holt-Winters (sesuai rumus di atas, supaya hasilnya sama dengan hitungan manual).
3. Grid search parameter (α, β, γ dari 0,1 sampai 0,9) untuk mencari MAPE terkecil.
4. Hitung MAE, RMSE, MAPE.
5. Validasi dengan `statsmodels.tsa.holtwinters.ExponentialSmoothing`.
6. Plot: data asli, ramalan in-sample tiap model, dan ramalan 2026.
7. Simpan ramalan 2026 ke CSV.

---

## 13. Daftar Pustaka

Format IEEE (sesuaikan nomor urut di laporan):

[1] Dinas Pariwisata Provinsi Bali, *Statistik Pariwisata 2025*. Denpasar: Disparda Provinsi Bali, 2026. [Online]. Available: https://cloud-ng.baliprov.go.id/disparda/buku-statistik-pariwisata-tahun-2025.pdf

[2] Badan Pusat Statistik Provinsi Bali, "Perkembangan Pariwisata Provinsi Bali," Berita Resmi Statistik, 2025. [Online]. Available: https://bali.bps.go.id

[3] R. J. Hyndman and G. Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed. Melbourne, Australia: OTexts, 2021. [Online]. Available: https://otexts.com/fpp3/

[4] C. C. Holt, "Forecasting seasonals and trends by exponentially weighted moving averages," *International Journal of Forecasting*, vol. 20, no. 1, pp. 5–10, 2004.

[5] P. R. Winters, "Forecasting sales by exponentially weighted moving averages," *Management Science*, vol. 6, no. 3, pp. 324–342, 1960.

[6] C. D. Lewis, *Industrial and Business Forecasting Methods*. London: Butterworths, 1982.

[7] Antara News Bali, "BPS Bali: dalam tiga bulan terakhir kedatangan wisman di Bali meningkat," 2026. [Online]. Available: https://bali.antaranews.com/berita/417671/dalam-tiga-bulan-terakhir-kedatangan-wisman-di-bali-meningkat
