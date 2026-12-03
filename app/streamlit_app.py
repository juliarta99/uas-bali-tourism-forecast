"""
Simulasi Peramalan Wisman Bali — Streamlit
==========================================
Jalankan dari folder root proyek:

    streamlit run app/streamlit_app.py

* Default  : memakai model hasil notebook (models/holt_winters_wisman.pkl)
* Simulasi : ubah model dan parameter α, β, γ, horizon, dan skenario
* Upload   : CSV/XLSX dengan kolom yang sama (periode, wisman) -> latih ulang
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from es_models import (MODEL_CLASSES, REQUIRED_COLUMNS, HoltWinters, build_bundle,  # noqa: E402
                       grid_search, load_bundle, validate_dataframe)

MODEL_PATH = ROOT / "models" / "holt_winters_wisman.pkl"
SEA, SUN, INK = "#0e6b86", "#f2643a", "#10222a"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

st.set_page_config(page_title="Simulasi Peramalan Wisman Bali", layout="wide")


# --------------------------------------------------------------------------
# Utilitas
# --------------------------------------------------------------------------
def rb(v: float) -> str:
    """Format angka Indonesia: 1.234.567"""
    return f"{v:,.0f}".replace(",", ".")


def label(periode: str) -> str:
    p = pd.Period(periode, freq="M")
    return f"{BULAN[p.month - 1]} {p.year}"


def future_periods(last: str, h: int) -> list[str]:
    start = pd.Period(last, freq="M") + 1
    return [str(start + i) for i in range(h)]


def make_model(name, a, b, g):
    cls = MODEL_CLASSES[name]
    return cls(a, b, g) if cls is not HoltWinters else cls(a, b, g, m=12)


@st.cache_resource
def load_default():
    return load_bundle(MODEL_PATH)


def read_upload(file) -> pd.DataFrame:
    name = file.name.lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(file, dtype=str)
    raw = file.getvalue().decode("utf-8-sig")
    sep = ";" if raw.splitlines()[0].count(";") > raw.splitlines()[0].count(",") else ","
    return pd.read_csv(io.StringIO(raw), sep=sep, dtype=str)


def line_chart(df, fitted=None, fc=None, fc_label="Ramalan", height=430):
    x = [label(p) for p in df["periode"]]
    fig = go.Figure()
    fig.add_scatter(x=x, y=df["wisman"], name="Aktual", mode="lines+markers",
                    line=dict(color=INK, width=2), marker=dict(size=5))
    if fitted is not None:
        fig.add_scatter(x=x, y=fitted, name="Hasil model (in-sample)", mode="lines",
                        line=dict(color=SEA, width=2.5))
    if fc is not None:
        fx = [x[-1]] + [label(p) for p in fc["periode"]]
        fy = [df["wisman"].iloc[-1]] + list(fc["ramalan"])
        fig.add_scatter(x=fx, y=fy, name=fc_label, mode="lines+markers",
                        line=dict(color=SUN, width=3, dash="dash"), marker=dict(size=6))
        fig.add_vrect(x0=fx[1], x1=fx[-1], fillcolor=SUN, opacity=0.07, line_width=0)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=1.08), yaxis_title="Kunjungan",
                      yaxis_tickformat=",.0f")
    return fig


# --------------------------------------------------------------------------
# Sidebar: sumber model
# --------------------------------------------------------------------------
default = load_default()

with st.sidebar:
    st.header("Sumber model")
    mode = st.radio("Pilih", ["Model bawaan (pickle)", "Upload data baru"], index=0,
                    help="Model bawaan = hasil notebook, dilatih dengan data resmi 2023–2025.")

    if mode == "Upload data baru":
        st.markdown(f"Kolom wajib: **`{REQUIRED_COLUMNS[0]}`** (format `YYYY-MM`) dan "
                    f"**`{REQUIRED_COLUMNS[1]}`** (angka). Minimal 24 bulan berurutan.")
        st.download_button("Unduh template CSV", default.data.to_csv(index=False).encode(),
                           "template_wisman.csv", "text/csv")
        up = st.file_uploader("Upload CSV / XLSX", type=["csv", "xlsx", "xls"])
        cara = st.selectbox("Cara melatih ulang",
                            ["Parameter sama dengan model bawaan", "Cari parameter terbaik (grid search)",
                             "Atur manual"])
        if cara == "Atur manual":
            ma = st.slider("α", 0.05, 0.95, 0.30, 0.05, key="ma")
            mb = st.slider("β", 0.05, 0.95, 0.10, 0.05, key="mb")
            mg = st.slider("γ", 0.05, 0.95, 0.30, 0.05, key="mg")
        if up is not None and st.button("Latih ulang", type="primary", width="stretch"):
            try:
                clean = validate_dataframe(read_upload(up))
                if cara == "Parameter sama dengan model bawaan":
                    p = {k: default.model.params[k] for k in ("alpha", "beta", "gamma")}
                elif cara == "Atur manual":
                    p = {"alpha": ma, "beta": mb, "gamma": mg}
                else:
                    best, _ = grid_search("Holt-Winters", clean["wisman"].to_numpy(float), eval_start=12)
                    p = {k: float(best.params[k]) for k in ("alpha", "beta", "gamma")}
                st.session_state["upload_bundle"] = build_bundle(
                    clean, params=p, horizon=12, source=f"Upload: {up.name}", eval_start=12)
                st.success(f"Model dilatih ulang dengan {len(clean)} bulan data.")
            except ValueError as e:
                st.error(f"Data tidak valid: {e}")
        if "upload_bundle" in st.session_state and st.button("Hapus hasil upload", width="stretch"):
            del st.session_state["upload_bundle"]
            st.rerun()

    st.divider()
    st.caption("UAS Pemodelan dan Simulasi · Informatika FMIPA Universitas Udayana")

use_upload = mode == "Upload data baru" and "upload_bundle" in st.session_state
B = st.session_state["upload_bundle"] if use_upload else default
df = B.data
y = df["wisman"].to_numpy(float)
P = B.model.params

# --------------------------------------------------------------------------
# Header & KPI
# --------------------------------------------------------------------------
st.title("Simulasi Peramalan Kunjungan Wisman ke Bali")
st.caption(f"Model Holt-Winters aditif · α={P['alpha']:.2f} · β={P['beta']:.2f} · γ={P['gamma']:.2f} · "
           f"Sumber: {B.source} · Dibuat: {B.created_at}")
if not use_upload and getattr(B, "provenance", None):
    st.caption(f"Data diekstrak otomatis dari PDF resmi Disparda/BPS (SHA-256 {B.provenance['sha256'][:12]}…), "
               "periode 2023–2025.")
if mode == "Upload data baru" and not use_upload:
    st.info("Belum ada data upload yang dilatih. Yang tampil masih model bawaan (pickle).")

last12 = y[-12:].sum()
fc12 = B.forecast["ramalan"].sum()
peak = B.forecast.loc[B.forecast["ramalan"].idxmax()]
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Total 12 bulan terakhir ({label(df.periode.iloc[-12])}–{label(df.periode.iloc[-1])})", rb(last12))
k2.metric("Ramalan 12 bulan ke depan", rb(fc12), f"{(fc12 / last12 - 1) * 100:+.1f}%")
k3.metric("MAPE in-sample", f"{B.metrics['MAPE']:.2f}%",
          help="Dihitung mulai bulan ke-13 (tahun pertama dipakai inisialisasi musim).")
k4.metric("Puncak ramalan", label(peak["periode"]), rb(peak["ramalan"]), delta_color="off")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Ramalan", "Simulasi parameter", "Perbandingan 3 model", "Komponen & iterasi", "Data"])

# --------------------------------------------------------------------------
# Tab 1 — Ramalan dari model aktif
# --------------------------------------------------------------------------
with tab1:
    c1, c2 = st.columns([1, 1])
    h = c1.slider("Horizon ramalan (bulan)", 1, 24, 12)
    skenario = c2.slider("Skenario penyesuaian (%)", -30, 30, 0, 5,
                         help="Simulasi kejadian luar (mis. kebijakan visa, bencana). "
                              "Ramalan dikali (1 + persen).")
    fc = pd.DataFrame({"periode": future_periods(df.periode.iloc[-1], h),
                       "ramalan": B.model.forecast(h) * (1 + skenario / 100)})
    st.plotly_chart(line_chart(df, B.model.fitted_, fc,
                               "Ramalan" + (f" (skenario {skenario:+d}%)" if skenario else "")),
                    width="stretch")
    if h > 12:
        st.warning("Horizon di atas 12 bulan memakai pola musim yang sama dan tren yang terus diperpanjang, "
                   "sehingga ketidakpastiannya makin besar.")
    show = fc.assign(bulan=fc.periode.map(label), ramalan=fc.ramalan.round(0).astype(int))[["periode", "bulan", "ramalan"]]
    a, b = st.columns([2, 1])
    a.dataframe(show.style.format({"ramalan": rb}), hide_index=True, width="stretch")
    b.metric("Total ramalan", rb(fc.ramalan.sum()))
    b.download_button("Unduh ramalan (CSV)", show.to_csv(index=False).encode(), "ramalan.csv", "text/csv")

# --------------------------------------------------------------------------
# Tab 2 — Simulasi parameter
# --------------------------------------------------------------------------
with tab2:
    st.markdown("Ubah model dan parameter untuk melihat pengaruhnya. Hasil dibandingkan dengan model aktif "
                "pada periode evaluasi yang sama (mulai bulan ke-13).")
    c1, c2 = st.columns([1, 2])
    with c1:
        nama = st.radio("Model", list(MODEL_CLASSES), index=2, horizontal=True)
        sa = st.slider("α — level", 0.05, 0.95, float(P["alpha"]), 0.05)
        sb = st.slider("β — tren", 0.05, 0.95, float(P["beta"]), 0.05, disabled=nama == "SES")
        sg = st.slider("γ — musim", 0.05, 0.95, float(P["gamma"]), 0.05, disabled=nama != "Holt-Winters")
        sim = make_model(nama, sa, sb, sg).fit(y)
        sc = sim.score(B.eval_start)
        base = B.metrics
        st.metric("MAE", rb(sc["MAE"]), f"{sc['MAE'] - base['MAE']:+,.0f}".replace(",", "."), delta_color="inverse")
        st.metric("RMSE", rb(sc["RMSE"]), f"{sc['RMSE'] - base['RMSE']:+,.0f}".replace(",", "."), delta_color="inverse")
        st.metric("MAPE", f"{sc['MAPE']:.2f}%", f"{sc['MAPE'] - base['MAPE']:+.2f} poin", delta_color="inverse")
        kat = "sangat baik" if sc["MAPE"] < 10 else "baik" if sc["MAPE"] < 20 else "cukup" if sc["MAPE"] < 50 else "buruk"
        st.caption(f"Kategori MAPE: **{kat}** (Lewis, 1982). Delta dibandingkan dengan model aktif.")
    with c2:
        sfc = pd.DataFrame({"periode": future_periods(df.periode.iloc[-1], 12), "ramalan": sim.forecast(12)})
        st.plotly_chart(line_chart(df, sim.fitted_, sfc, f"Ramalan {nama}"), width="stretch")
        tips = {
            "SES": "SES hanya punya level, sehingga ramalannya datar dan tidak bisa membedakan Juli dengan Februari.",
            "Holt": "Holt menangkap tren, tetapi belum mengenal musim. Bulan puncak diramal terlalu rendah.",
            "Holt-Winters": "Holt-Winters menangkap level, tren, dan musim. α besar = reaktif, γ besar = pola musim cepat menyesuaikan tahun terbaru.",
        }
        st.info(tips[nama])

# --------------------------------------------------------------------------
# Tab 3 — Perbandingan 3 model
# --------------------------------------------------------------------------
with tab3:
    st.markdown("Tiga model ini bertingkat: **SES** (level) → **Holt** (+ tren) → **Holt-Winters** (+ musim). "
                "Membandingkannya menunjukkan komponen mana yang benar-benar dibutuhkan data.")
    comp = B.comparison.copy()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("In-sample (periode evaluasi sama)")
        st.dataframe(comp[["model", "MAE", "RMSE", "MAPE"]].style.format(
            {"MAE": rb, "RMSE": rb, "MAPE": "{:.2f}%"}), hide_index=True, width="stretch")
        fig = go.Figure(go.Bar(x=comp["model"], y=comp["MAPE"], text=comp["MAPE"].map(lambda v: f"{v:.2f}%"),
                               marker_color=[SEA, SEA, SUN][: len(comp)]))
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), yaxis_title="MAPE (%)")
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("Uji holdout (12 bulan terakhir disembunyikan)")
        if len(B.holdout):
            st.dataframe(B.holdout.style.format({"MAE": rb, "RMSE": rb, "MAPE": "{:.2f}%"}),
                         hide_index=True, width="stretch")
            st.caption("Model dilatih tanpa 12 bulan terakhir, lalu ramalannya dibandingkan dengan data asli. "
                       "Uji ini lebih jujur karena model belum pernah melihat data tersebut.")
        else:
            st.info("Uji holdout butuh minimal 36 bulan data.")

# --------------------------------------------------------------------------
# Tab 4 — Komponen & iterasi
# --------------------------------------------------------------------------
with tab4:
    hist = B.model.history([label(p) for p in df.periode])
    h2 = hist.dropna(subset=["level"])
    c1, c2, c3 = st.columns(3)
    for col, key, title, kind in ((c1, "level", "Level L(t)", "line"), (c2, "tren", "Tren T(t)", "bar"),
                                  (c3, "musim", "Indeks musim S(t)", "bar")):
        if kind == "line":
            f = go.Figure(go.Scatter(x=h2.periode, y=h2[key], line=dict(color=SEA, width=2.5)))
        else:
            colors = [SUN if v > 0 else SEA for v in h2[key]] if key == "musim" else SEA
            f = go.Figure(go.Bar(x=h2.periode, y=h2[key], marker_color=colors))
        f.update_layout(title=title, height=260, margin=dict(l=10, r=10, t=40, b=10), yaxis_tickformat=",.0f")
        col.plotly_chart(f, width="stretch")
    init = B.model.init_
    st.markdown(f"**Inisialisasi:** L₀ = {rb(init['L0'])} (rata-rata tahun pertama) · "
                f"T₀ = {rb(init['T0'])} per bulan · S awal = Y tahun pertama − L₀")
    st.dataframe(hist.style.format({c: "{:,.2f}" for c in hist.columns if c not in ("t", "periode")}, na_rep="–"),
                 hide_index=True, width="stretch", height=420)
    st.download_button("Unduh tabel iterasi (CSV)", hist.to_csv(index=False).encode(), "iterasi_holt_winters.csv")

# --------------------------------------------------------------------------
# Tab 5 — Data
# --------------------------------------------------------------------------
with tab5:
    c1, c2 = st.columns([1, 1])
    c1.dataframe(df.assign(bulan=df.periode.map(label)).style.format({"wisman": rb}),
                 hide_index=True, width="stretch", height=460)
    with c2:
        st.markdown(f"**Sumber:** {B.source}")
        pv = getattr(B, "provenance", None)
        if pv:
            st.markdown(
                f"**Jejak data resmi**  \n"
                f"URL: {pv['url']}  \n"
                f"Berkas: `{pv['file']}` ({pv['size_bytes']:,} byte)  \n"
                f"SHA-256: `{pv['sha256']}`  \n"
                f"Tabel 5 hlm. {pv['pages_tabel5']} · cek silang Tabel 6 hlm. {pv['pages_tabel6']}: "
                f"{pv['checks'].get('tabel6_cocok')} cocok  \n"
                f"Diekstrak: {pv['extracted_at']}  \n"
                "Periode pemodelan 2023–2025; data 2021–2022 (pandemi) tidak dipakai.")
        st.markdown("""
**Format untuk upload**

| periode | wisman |
|---|---|
| 2023-01 | 331785 |
| 2023-02 | 323510 |
| … | … |

* Kolom harus persis `periode` dan `wisman` (huruf besar/kecil bebas).
* `periode` berformat `YYYY-MM`, bulanan, berurutan, tanpa bulan yang hilang.
* Minimal 24 bulan karena Holt-Winters butuh dua musim untuk inisialisasi.
* Angka boleh memakai titik ribuan (331.785).
""")
        tahun = pd.Series(y, index=pd.PeriodIndex(df.periode, freq="M")).groupby(lambda p: p.year).sum()
        st.dataframe(tahun.rename("total").to_frame().style.format(rb), width="stretch")
