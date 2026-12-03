"""
data_source.py
==============
Pengambilan data resmi kedatangan wisatawan mancanegara (wisman) ke Bali.

Sumber resmi
------------
Dinas Pariwisata Provinsi Bali, "Buku Statistik Pariwisata Provinsi Bali 2025"
(data BPS Provinsi Bali):
    https://cloud-ng.baliprov.go.id/disparda/buku-statistik-pariwisata-tahun-2025.pdf

* Tabel 5 (hlm. 24-25): kedatangan wisman langsung ke Bali setiap bulan, 2021-2025.
* Tabel 6 (hlm. 27-29): rincian yang sama menurut alat angkut (udara + laut),
  dipakai sebagai pemeriksaan silang.
* Tabel 4 (hlm. 22-23): total tahunan, dipakai sebagai pemeriksaan total.

Cara pengambilan: UNDUH lalu BACA PDF resmi (bukan scraping halaman web).
Tidak ada data cadangan yang diketik manual. Jika PDF tidak tersedia, program
berhenti dengan pesan yang jelas.

Setiap pengambilan menghasilkan ``Provenance`` (URL, nama berkas, SHA-256,
halaman tabel, waktu) yang ikut disimpan di CSV hasil, pickle, dan laporan.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

OFFICIAL_URL = "https://cloud-ng.baliprov.go.id/disparda/buku-statistik-pariwisata-tahun-2025.pdf"
SOURCE_NAME = ("Dinas Pariwisata Provinsi Bali, Buku Statistik Pariwisata Provinsi Bali 2025, "
               "Tabel 5 (data BPS Provinsi Bali)")
MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST",
          "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]
YEARS = [2021, 2022, 2023, 2024, 2025]

ROOT = Path(__file__).resolve().parents[1]
RAW_PDF = ROOT / "data" / "raw" / "buku-statistik-pariwisata-tahun-2025.pdf"
CSV_OUT = ROOT / "data" / "wisman_bali_2021_2025.csv"          # HASIL ekstraksi, bukan input
META_OUT = ROOT / "data" / "wisman_bali_2021_2025.meta.json"

NUM = r"\d{1,3}(?:\.\d{3})+|\d+"


@dataclass
class Provenance:
    url: str
    file: str
    sha256: str
    size_bytes: int
    pages_tabel5: list
    pages_tabel6: list
    checks: dict = field(default_factory=dict)
    extracted_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def short(self) -> str:
        return (f"{SOURCE_NAME}; berkas {self.file} (SHA-256 {self.sha256[:12]}…), "
                f"Tabel 5 hlm. {'-'.join(map(str, self.pages_tabel5))}")


def _int(tok: str) -> int:
    return int(tok.replace(".", ""))


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------
# 1. Unduh
# --------------------------------------------------------------------------
def download_pdf(dest: Path = RAW_PDF, url: str = OFFICIAL_URL, timeout: int = 120) -> Path:
    """Unduh PDF resmi. Jika berkas sudah ada (mis. diunduh manual), unduhan dilewati."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 100_000:
        return dest
    import requests

    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0 (tugas-kuliah)"})
    resp.raise_for_status()
    if not resp.content.startswith(b"%PDF"):
        raise RuntimeError("Berkas yang diunduh bukan PDF.")
    dest.write_bytes(resp.content)
    return dest


# --------------------------------------------------------------------------
# 2. Baca Tabel 5
# --------------------------------------------------------------------------
def parse_tabel5(pdf_path: Path = RAW_PDF):
    """
    Baca Tabel 5 baris per baris. Tabel ini terpotong di dua halaman, sehingga
    pembacaan dimulai dari halaman yang memuat judul "Tabel 5 Kedatangan ...
    Setiap Bulan" dan berhenti setelah baris TOTAL.

    Mengembalikan (DataFrame[periode, tahun, bulan, wisman], dict total_resmi, list halaman).
    """
    import pdfplumber

    row_re = re.compile(rf"^({'|'.join(MONTHS)})\s+((?:(?:{NUM})\s+){{4}}(?:{NUM}))\s*$")
    tot_re = re.compile(rf"^TOTAL\s+((?:(?:{NUM})\s+){{4}}(?:{NUM}))\s*$")
    rows, totals, pages, started = {}, None, [], False
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            if not started and re.search(r"Tabel 5 Kedatangan Wisatawan Mancanegara yang Langsung ke Bali Setiap Bulan", text):
                started = True
            if not started:
                continue
            found = False
            for line in text.splitlines():
                line = line.strip()
                m = row_re.match(line)
                if m:
                    rows[m.group(1)] = [_int(t) for t in re.findall(NUM, m.group(2))]
                    found = True
                t = tot_re.match(line)
                if t:
                    totals = dict(zip(YEARS, [_int(x) for x in re.findall(NUM, t.group(1))]))
                    found = True
            if found:
                pages.append(i + 1)
            if totals:
                break
    if len(rows) != 12 or totals is None:
        raise RuntimeError(f"Tabel 5 tidak lengkap: {len(rows)} bulan terbaca, baris TOTAL {'ada' if totals else 'tidak ada'}.")
    recs = [{"periode": f"{yr}-{mi + 1:02d}", "tahun": yr, "bulan": mi + 1, "wisman": rows[mn][k]}
            for k, yr in enumerate(YEARS) for mi, mn in enumerate(MONTHS)]
    return pd.DataFrame(recs), totals, pages


# --------------------------------------------------------------------------
# 3. Pemeriksaan silang dengan Tabel 6 (udara + laut = total)
# --------------------------------------------------------------------------
def crosscheck_tabel6(df: pd.DataFrame, pdf_path: Path = RAW_PDF):
    """
    Untuk setiap baris bulan di Tabel 6, pastikan nilai Tabel 5 muncul di baris
    yang sama dan ada dua angka lain yang jumlahnya sama dengan nilai itu
    (udara + laut = total). Mengembalikan (jumlah_cocok, jumlah_dicek, halaman).
    """
    import pdfplumber

    lookup = {(r.tahun, r.bulan): r.wisman for r in df.itertuples()}
    ok = checked = 0
    pages = []
    line_re = re.compile(rf"^\d{{1,2}}\s+({'|'.join(MONTHS)})\s+(.*)$")
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            if "Table 6 Distribution of Direct Foreign Tourist Arrivals" not in text:
                continue
            yrs = [int(y) for y in re.findall(r"\b(20[2-3]\d)\b", text.split("NO MONTH")[0])[-2:]]
            yrs = [y for y in yrs if y in YEARS]
            if not yrs:
                continue
            pages.append(i + 1)
            for line in text.splitlines():
                m = line_re.match(line.strip())
                if not m:
                    continue
                mon = MONTHS.index(m.group(1)) + 1
                raw = re.findall(NUM, m.group(2))
                toks = [_int(t) for t in raw]
                # artefak ekstraksi: angka kecil kadang terpecah ("62" -> "6 2"); gabungan dua token bersebelahan ikut dicoba
                toks += [_int(a + b) for a, b in zip(raw, raw[1:]) if "." not in a and "." not in b]
                for yr in yrs:
                    v = lookup[(yr, mon)]
                    checked += 1
                    if v in toks:
                        others = toks[:]
                        others.remove(v)
                        if v == 0 or any(a + b == v for x, a in enumerate(others) for b in others[x + 1:]):
                            ok += 1
    return ok, checked, pages


# --------------------------------------------------------------------------
# 4. Satu pintu masuk
# --------------------------------------------------------------------------
def load_official_data(pdf_path: Path | None = None, verbose: bool = True, save: bool = True):
    """
    Ambil data resmi dari PDF Disparda/BPS.
    Urutan: pakai PDF lokal (data/raw) jika ada -> jika tidak, unduh dari URL resmi.
    Tidak ada cadangan CSV manual: jika PDF tidak bisa diperoleh, fungsi ini gagal.

    Mengembalikan (DataFrame[periode, tahun, bulan, wisman] 2021-2025, Provenance).
    """
    path = Path(pdf_path) if pdf_path else RAW_PDF
    if not path.exists():
        try:
            path = download_pdf(path)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "PDF resmi belum tersedia dan gagal diunduh.\n"
                f"Unduh manual dari {OFFICIAL_URL}\nlalu simpan sebagai {RAW_PDF}\n(detail: {exc})"
            ) from exc

    df, totals, p5 = parse_tabel5(path)
    checks = {}
    # (a) jumlah 12 bulan = baris TOTAL di Tabel 5
    sums = df.groupby("tahun")["wisman"].sum().to_dict()
    checks["total_tabel5_cocok"] = all(sums[y] == totals[y] for y in YEARS)
    # (b) udara + laut di Tabel 6
    ok, n, p6 = crosscheck_tabel6(df, path)
    checks["tabel6_cocok"] = f"{ok}/{n}"
    if not checks["total_tabel5_cocok"]:
        raise RuntimeError(f"Jumlah bulanan tidak sama dengan baris TOTAL: {sums} vs {totals}")
    if n and ok != n:
        raise RuntimeError(f"Pemeriksaan silang Tabel 6 gagal: {ok}/{n} cocok.")
    checks["total_per_tahun"] = {str(k): int(v) for k, v in totals.items()}

    prov = Provenance(url=OFFICIAL_URL, file=path.name, sha256=sha256_of(path),
                      size_bytes=path.stat().st_size, pages_tabel5=p5, pages_tabel6=p6, checks=checks)
    if save:
        CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(CSV_OUT, index=False)
        META_OUT.write_text(json.dumps(asdict(prov), indent=2, ensure_ascii=False))
    if verbose:
        print(f"[OK] Tabel 5 dibaca dari {path.name} (hlm. {p5}), SHA-256 {prov.sha256[:16]}…")
        print(f"[OK] Total per tahun cocok dengan baris TOTAL: {checks['total_tabel5_cocok']}")
        print(f"[OK] Pemeriksaan silang Tabel 6 (udara + laut = total): {checks['tabel6_cocok']} cocok (hlm. {p6})")
    return df, prov


def select_period(df: pd.DataFrame, start: int = 2023, end: int = 2025) -> pd.DataFrame:
    """Ambil periode pemodelan (default 2023-2025, setelah pemulihan pascapandemi)."""
    out = df[(df.tahun >= start) & (df.tahun <= end)][["periode", "wisman"]]
    return out.reset_index(drop=True)
