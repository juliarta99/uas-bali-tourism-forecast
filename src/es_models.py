"""
es_models.py
============
Implementasi manual model runtun waktu Exponential Smoothing:

* ``SES``          - Single Exponential Smoothing   (komponen: level)
* ``Holt``         - Double Exponential Smoothing   (komponen: level + tren)
* ``HoltWinters``  - Triple Exponential Smoothing aditif (level + tren + musim)

Rumus dibuat persis sama dengan perhitungan manual di laporan, sehingga
angka di program == angka di hitungan tangan.

Modul ini dipakai bersama oleh notebook (pelatihan + pembuatan pickle) dan
aplikasi Streamlit (memuat pickle, simulasi, dan latih ulang). Karena pickle
menyimpan objek dari kelas di modul ini, kedua program harus mengimpor
``es_models`` dari lokasi yang sama (folder ``src``).
"""
from __future__ import annotations

import itertools
import pickle
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

__all__ = [
    "SES", "Holt", "HoltWinters", "MODEL_CLASSES",
    "mae", "rmse", "mape", "evaluate",
    "grid_search", "compare_models", "holdout_test",
    "ForecastBundle", "build_bundle", "save_bundle", "load_bundle",
    "validate_dataframe", "REQUIRED_COLUMNS",
]

REQUIRED_COLUMNS = ["periode", "wisman"]
GRID = [round(x, 1) for x in np.arange(0.1, 1.0, 0.1)]


# --------------------------------------------------------------------------
# Ukuran error
# --------------------------------------------------------------------------
def _clean(y, f):
    y = np.asarray(y, dtype=float)
    f = np.asarray(f, dtype=float)
    mask = ~np.isnan(f)
    return y[mask], f[mask]


def mae(y, f) -> float:
    """Mean Absolute Error: rata-rata |Y - F|."""
    y, f = _clean(y, f)
    return float(np.mean(np.abs(y - f)))


def rmse(y, f) -> float:
    """Root Mean Squared Error: akar rata-rata (Y - F)^2."""
    y, f = _clean(y, f)
    return float(np.sqrt(np.mean((y - f) ** 2)))


def mape(y, f) -> float:
    """Mean Absolute Percentage Error (dalam persen)."""
    y, f = _clean(y, f)
    return float(np.mean(np.abs(y - f) / y) * 100)


def evaluate(y, f) -> dict:
    """Kembalikan MAE, RMSE, MAPE dalam satu dict."""
    return {"MAE": mae(y, f), "RMSE": rmse(y, f), "MAPE": mape(y, f)}


# --------------------------------------------------------------------------
# Kelas dasar
# --------------------------------------------------------------------------
class _BaseES:
    """Kerangka bersama untuk ketiga model."""

    name = "base"
    min_length = 2

    def __init__(self, alpha: float = 0.3, beta: float = 0.1, gamma: float = 0.3):
        self.alpha, self.beta, self.gamma = alpha, beta, gamma
        self.y_: np.ndarray | None = None
        self.fitted_: np.ndarray | None = None
        self.rows_: list[dict] = []

    # -- dipakai subclass ---------------------------------------------------
    def _check(self, y):
        y = np.asarray(y, dtype=float)
        if len(y) < self.min_length:
            raise ValueError(f"{self.name} butuh minimal {self.min_length} data, diberi {len(y)}.")
        if np.isnan(y).any():
            raise ValueError("Data mengandung nilai kosong (NaN).")
        return y

    # -- antarmuka umum -----------------------------------------------------
    @property
    def params(self) -> dict:
        return {"alpha": self.alpha}

    def fit(self, y):  # pragma: no cover - di-override
        raise NotImplementedError

    def forecast(self, h: int) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError

    def history(self, labels=None) -> pd.DataFrame:
        """Tabel iterasi (t, aktual, ramalan, error, komponen)."""
        df = pd.DataFrame(self.rows_)
        if labels is not None:
            df.insert(1, "periode", [labels[t] for t in df["t"]])
        df["t"] = df["t"] + 1  # mulai dari 1 seperti di laporan
        return df

    def score(self, start: int = 0) -> dict:
        """Error in-sample mulai indeks ``start`` (0-based)."""
        return evaluate(self.y_[start:], self.fitted_[start:])

    def __repr__(self):
        p = ", ".join(f"{k}={v}" for k, v in self.params.items())
        return f"{self.__class__.__name__}({p})"


# --------------------------------------------------------------------------
# 1) Single Exponential Smoothing
# --------------------------------------------------------------------------
class SES(_BaseES):
    """F(t+1) = a*Y(t) + (1-a)*F(t), dengan F(1) = Y(1)."""

    name = "SES"
    min_length = 2

    def fit(self, y):
        y = self._check(y)
        a = self.alpha
        f = [y[0]]
        for t in range(1, len(y)):
            f.append(a * y[t - 1] + (1 - a) * f[t - 1])
        self.y_, self.fitted_ = y, np.array(f)
        self.next_ = a * y[-1] + (1 - a) * f[-1]
        self.rows_ = [{"t": t, "aktual": y[t], "ramalan": f[t], "error": y[t] - f[t]} for t in range(len(y))]
        return self

    def forecast(self, h: int) -> np.ndarray:
        return np.full(h, self.next_)


# --------------------------------------------------------------------------
# 2) Holt (Double Exponential Smoothing)
# --------------------------------------------------------------------------
class Holt(_BaseES):
    """
    L(t) = a*Y(t) + (1-a)*(L(t-1)+T(t-1))
    T(t) = b*(L(t)-L(t-1)) + (1-b)*T(t-1)
    F(t+h) = L(t) + h*T(t)
    Inisialisasi: L(1)=Y(1), T(1)=Y(2)-Y(1)
    """

    name = "Holt"
    min_length = 3

    @property
    def params(self):
        return {"alpha": self.alpha, "beta": self.beta}

    def fit(self, y):
        y = self._check(y)
        a, b = self.alpha, self.beta
        L, T = y[0], y[1] - y[0]
        fitted = [np.nan]
        rows = [{"t": 0, "aktual": y[0], "ramalan": np.nan, "error": np.nan, "level": L, "tren": T}]
        for t in range(1, len(y)):
            f = L + T
            L_new = a * y[t] + (1 - a) * (L + T)
            T = b * (L_new - L) + (1 - b) * T
            L = L_new
            fitted.append(f)
            rows.append({"t": t, "aktual": y[t], "ramalan": f, "error": y[t] - f, "level": L, "tren": T})
        self.y_, self.fitted_, self.rows_ = y, np.array(fitted), rows
        self.level_, self.trend_ = L, T
        return self

    def forecast(self, h: int) -> np.ndarray:
        return np.array([self.level_ + k * self.trend_ for k in range(1, h + 1)])


# --------------------------------------------------------------------------
# 3) Holt-Winters aditif (Triple Exponential Smoothing)
# --------------------------------------------------------------------------
class HoltWinters(_BaseES):
    """
    L(t) = a*(Y(t)-S(t-m)) + (1-a)*(L(t-1)+T(t-1))
    T(t) = b*(L(t)-L(t-1)) + (1-b)*T(t-1)
    S(t) = g*(Y(t)-L(t))   + (1-g)*S(t-m)
    F(t+h) = L(t) + h*T(t) + S(t-m+h)

    Inisialisasi dari dua musim pertama:
      L0 = rata-rata musim ke-1
      T0 = (rata-rata musim ke-2 - rata-rata musim ke-1) / m
      S  = Y(musim ke-1) - L0
    """

    name = "Holt-Winters"

    def __init__(self, alpha=0.3, beta=0.1, gamma=0.3, m: int = 12):
        super().__init__(alpha, beta, gamma)
        self.m = m

    @property
    def min_length(self):  # butuh dua musim penuh untuk inisialisasi
        return 2 * self.m

    @property
    def params(self):
        return {"alpha": self.alpha, "beta": self.beta, "gamma": self.gamma, "m": self.m}

    def fit(self, y):
        y = self._check(y)
        a, b, g, m = self.alpha, self.beta, self.gamma, self.m
        L = y[:m].mean()
        T = (y[m:2 * m].mean() - y[:m].mean()) / m
        S = list(y[:m] - L)
        self.init_ = {"L0": L, "T0": T, "S0": np.array(S)}
        fitted = [np.nan] * m
        rows = [{"t": t, "aktual": y[t], "ramalan": np.nan, "error": np.nan,
                 "level": np.nan, "tren": np.nan, "musim": S[t]} for t in range(m)]
        for t in range(m, len(y)):
            s = S[t - m]
            f = L + T + s
            L_new = a * (y[t] - s) + (1 - a) * (L + T)
            T_new = b * (L_new - L) + (1 - b) * T
            S.append(g * (y[t] - L_new) + (1 - g) * s)
            L, T = L_new, T_new
            fitted.append(f)
            rows.append({"t": t, "aktual": y[t], "ramalan": f, "error": y[t] - f,
                         "level": L, "tren": T, "musim": S[t]})
        self.y_, self.fitted_, self.rows_ = y, np.array(fitted), rows
        self.level_, self.trend_, self.season_ = L, T, np.array(S)
        return self

    def forecast(self, h: int) -> np.ndarray:
        n, m = len(self.y_), self.m
        last = self.season_[n - m:n]  # indeks musim satu musim terakhir
        return np.array([self.level_ + k * self.trend_ + last[(k - 1) % m] for k in range(1, h + 1)])


MODEL_CLASSES = {"SES": SES, "Holt": Holt, "Holt-Winters": HoltWinters}


# --------------------------------------------------------------------------
# Tuning, perbandingan, uji holdout
# --------------------------------------------------------------------------
def _make(name, a, b, g, m=12):
    cls = MODEL_CLASSES[name]
    return cls(a, b, g, m=m) if cls is HoltWinters else cls(a, b, g)


def grid_search(name: str, y, eval_start: int = 12, metric: str = "MAPE", grid=GRID, m: int = 12):
    """
    Coba semua kombinasi parameter (0,1 ... 0,9) dan pilih yang error-nya
    terkecil pada data mulai indeks ``eval_start``.
    Mengembalikan (model_terbaik_sudah_fit, DataFrame_semua_hasil).
    """
    betas = grid if name in ("Holt", "Holt-Winters") else [None]
    gammas = grid if name == "Holt-Winters" else [None]
    rows = []
    for a, b, g in itertools.product(grid, betas, gammas):
        mdl = _make(name, a, b or 0.1, g or 0.3, m).fit(y)
        sc = mdl.score(eval_start)
        rows.append({"alpha": a, "beta": b, "gamma": g, **sc})
    res = pd.DataFrame(rows).sort_values(metric).reset_index(drop=True)
    best = res.iloc[0]
    model = _make(name, best.alpha, best.beta if pd.notna(best.beta) else 0.1,
                  best.gamma if pd.notna(best.gamma) else 0.3, m).fit(y)
    return model, res


def compare_models(y, params: dict | None = None, eval_start: int = 12, m: int = 12) -> pd.DataFrame:
    """Bandingkan tiga model pada periode evaluasi yang SAMA (mulai ``eval_start``)."""
    params = params or {"alpha": 0.3, "beta": 0.1, "gamma": 0.3}
    out = []
    for name in MODEL_CLASSES:
        mdl = _make(name, params["alpha"], params["beta"], params["gamma"], m)
        if len(y) < mdl.min_length:
            continue
        mdl.fit(y)
        out.append({"model": name, **{k: v for k, v in mdl.params.items() if k != "m"}, **mdl.score(eval_start)})
    return pd.DataFrame(out)


def holdout_test(name: str, y, test_size: int = 12, params: dict | None = None, m: int = 12) -> dict:
    """
    Uji out-of-sample: latih pada data awal, ramal ``test_size`` periode,
    lalu bandingkan dengan data aktual yang disembunyikan.
    """
    params = params or {"alpha": 0.3, "beta": 0.1, "gamma": 0.3}
    y = np.asarray(y, dtype=float)
    train, test = y[:-test_size], y[-test_size:]
    mdl = _make(name, params["alpha"], params["beta"], params["gamma"], m).fit(train)
    fc = mdl.forecast(test_size)
    return {"model": mdl, "forecast": fc, "actual": test, **evaluate(test, fc)}


# --------------------------------------------------------------------------
# Validasi data upload
# --------------------------------------------------------------------------
def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pastikan data punya kolom yang sama dengan dataset resmi:
        periode : YYYY-MM (bulanan, berurutan, tanpa lompatan)
        wisman  : angka positif
    Mengembalikan DataFrame bersih (periode sebagai string YYYY-MM).
    Melempar ValueError dengan pesan yang jelas jika tidak valid.
    """
    cols = [str(c).strip().lower() for c in df.columns]
    if sorted(cols) != sorted(REQUIRED_COLUMNS):
        raise ValueError(
            f"Kolom harus persis {REQUIRED_COLUMNS}. Kolom di file: {list(df.columns)}"
        )
    df = df.copy()
    df.columns = cols
    df = df[REQUIRED_COLUMNS]
    try:
        per = pd.to_datetime(df["periode"].astype(str).str.strip(), format="%Y-%m")
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Kolom 'periode' harus berformat YYYY-MM, contoh 2025-01.") from exc
    wis = pd.to_numeric(df["wisman"].astype(str).str.replace(r"[.,\s]", "", regex=True), errors="coerce")
    if wis.isna().any():
        bad = df.loc[wis.isna(), "periode"].tolist()
        raise ValueError(f"Kolom 'wisman' berisi nilai bukan angka pada periode: {bad}")
    if (wis <= 0).any():
        raise ValueError("Kolom 'wisman' harus bernilai positif.")
    out = pd.DataFrame({"periode": per, "wisman": wis.astype(float)}).sort_values("periode")
    if out["periode"].duplicated().any():
        raise ValueError("Ada periode yang muncul lebih dari sekali.")
    expected = pd.date_range(out["periode"].iloc[0], out["periode"].iloc[-1], freq="MS")
    if len(expected) != len(out):
        missing = sorted(set(expected.strftime("%Y-%m")) - set(out["periode"].dt.strftime("%Y-%m")))
        raise ValueError(f"Data bulanan tidak boleh bolong. Periode yang hilang: {missing}")
    if len(out) < 24:
        raise ValueError(f"Minimal 24 bulan (2 musim) untuk Holt-Winters. Data hanya {len(out)} bulan.")
    out["periode"] = out["periode"].dt.strftime("%Y-%m")
    return out.reset_index(drop=True)


# --------------------------------------------------------------------------
# Bundle untuk pickle
# --------------------------------------------------------------------------
@dataclass
class ForecastBundle:
    """Semua yang dibutuhkan Streamlit untuk menampilkan hasil tanpa melatih ulang."""
    model: HoltWinters
    data: pd.DataFrame                 # periode, wisman
    comparison: pd.DataFrame           # perbandingan 3 model
    holdout: pd.DataFrame              # hasil uji out-of-sample
    forecast: pd.DataFrame             # periode, ramalan
    metrics: dict
    source: str
    eval_start: int = 12
    provenance: dict | None = None
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    version: str = "1.0"


def _future_periods(last: str, h: int) -> list[str]:
    start = pd.Period(last, freq="M") + 1
    return [str(start + i) for i in range(h)]


def build_bundle(df: pd.DataFrame, params: dict | None = None, horizon: int = 12,
                 source: str = "", eval_start: int = 12, provenance: dict | None = None) -> ForecastBundle:
    """Latih Holt-Winters pada seluruh data + siapkan tabel pendukung."""
    params = params or {"alpha": 0.3, "beta": 0.1, "gamma": 0.3}
    y = df["wisman"].to_numpy(dtype=float)
    model = HoltWinters(params["alpha"], params["beta"], params["gamma"]).fit(y)
    comp = compare_models(y, params, eval_start)
    hold = []
    if len(y) >= 36:
        for name in MODEL_CLASSES:
            r = holdout_test(name, y, 12, params)
            hold.append({"model": name, "MAE": r["MAE"], "RMSE": r["RMSE"], "MAPE": r["MAPE"]})
    fc = pd.DataFrame({"periode": _future_periods(df["periode"].iloc[-1], horizon),
                       "ramalan": model.forecast(horizon)})
    return ForecastBundle(model=model, data=df.reset_index(drop=True), comparison=comp,
                          holdout=pd.DataFrame(hold), forecast=fc,
                          metrics=model.score(eval_start), source=source, eval_start=eval_start,
                          provenance=provenance)


def save_bundle(bundle: ForecastBundle, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(bundle, fh)
    return path


def load_bundle(path) -> ForecastBundle:
    with open(path, "rb") as fh:
        return pickle.load(fh)
