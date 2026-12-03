"""Forecast the US retail egg price for the next three months.

Uses the best backtested model (own price history + season + wholesale egg
price), fitted on all data to date. The range around each forecast is the middle
80% of that model's past errors at the same horizon, taken from the backtest.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from baseline import MODELS, TRAIN_START, backtest, features, load, month_dummies

MODEL = "ar_wholesale"
HORIZONS = (1, 2, 3)


def predict(df: pd.DataFrame, h: int) -> float:
    lp = np.log(df["eggs"])
    feats = features(df)[MODELS[MODEL]]
    target = lp.shift(-h) - lp
    target_ok = (df["eggs_observed"].shift(-h, fill_value=False) & df["eggs_observed"]).to_numpy()
    target_month = (df.index + pd.DateOffset(months=h)).month
    X = np.hstack([feats.to_numpy(), month_dummies(target_month)])
    rows = (df.index >= TRAIN_START) & target_ok & ~np.isnan(X).any(axis=1)
    model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    model.fit(X[rows], target[rows])
    return float(df["eggs"].iloc[-1] * np.exp(model.predict(X[[-1]])[0]))


def main() -> None:
    df = load()
    last = df.index[-1]
    print(f"Latest published price: ${df['eggs'].iloc[-1]:.2f}/dozen ({last:%B %Y})\n")
    print(f"{'month':15s} {'forecast':>9s} {'80% range':>16s} {'typical error':>14s}")
    for h in HORIZONS:
        point = predict(df, h)
        past = backtest(df, h)
        ratio = np.log(past["actual"] / past[MODEL])
        lo, hi = point * np.exp(ratio.quantile([0.1, 0.9]))
        mae = (past[MODEL] - past["actual"]).abs().mean()
        month = last + pd.DateOffset(months=h)
        print(f"{month:%B %Y}".ljust(15) + f" {point:9.2f} {f'{lo:.2f} to {hi:.2f}':>16s} {mae:14.2f}")


if __name__ == "__main__":
    main()
