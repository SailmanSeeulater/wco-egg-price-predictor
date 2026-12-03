"""Shared helpers for the gas and coffee price models."""

from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"


def fred(series_id: str, refresh: bool = False) -> pd.Series:
    """Download a FRED series (no API key) to data/raw/ and return it without blanks."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{series_id}.csv"
    if refresh or not path.exists():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        with urlopen(url, timeout=90) as resp:
            path.write_bytes(resp.read())
    s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(s, errors="coerce").dropna().rename(series_id)


def fit_predict(X: np.ndarray, y: np.ndarray, rows: np.ndarray, at: int, alpha: float) -> float:
    """Fit a ridge regression on the given rows and predict the row at index `at`."""
    model = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
    model.fit(X[rows], y[rows])
    return float(model.predict(X[[at]])[0])


def score(preds: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    """Error of each model against actual prices. `preds` needs actual and now columns."""
    err = preds[models].sub(preds["actual"], axis=0).abs()
    pct = err.div(preds["actual"], axis=0)
    moved = preds["actual"] != preds["now"]
    actual_dir = np.sign(preds["actual"] - preds["now"])
    out = pd.DataFrame({
        "avg_error": err.mean(),
        "avg_error_pct": pct.mean() * 100,
        "within_5pct": (pct <= 0.05).mean() * 100,
    })
    out["vs_naive"] = out["avg_error"] / out.loc["naive", "avg_error"]  # below 1 beats naive
    out["direction_right_pct"] = [
        np.nan if m == "naive"
        else (np.sign(preds[m] - preds["now"])[moved] == actual_dir[moved]).mean() * 100
        for m in models
    ]
    return out
