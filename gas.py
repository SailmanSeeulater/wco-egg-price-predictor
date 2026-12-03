"""US regular gasoline pump price ($/gallon, weekly): backtest and forecast.

Every forecast is made on a Monday using that Monday's pump price and wholesale
prices as of the previous Friday's close, and is scored against the pump price h weeks
later. Models are refit each week on an expanding window.

Models
  naive        price stays where it is
  ar           recent pump price changes + time of year
  passthrough  ar + wholesale gasoline: how far the pump price sits above
               wholesale versus its 1-year norm, and recent wholesale moves
  full         passthrough + crude oil, Gulf Coast wholesale, and separate
               effects for wholesale rises and falls (pump prices rise faster
               than they fall)

Run with --refresh to re-download the data.
"""

import sys

import numpy as np
import pandas as pd

from common import ROOT, fit_predict, fred, score

HORIZONS = (1, 2, 4)  # weeks
TRAIN_START = "1995-01-01"
TEST_START = "2010-01-01"
ALPHA = 1.0

AR = ["d_r1", "d_r2", "sin1", "cos1", "sin2", "cos2"]
PASSTHROUGH = AR + ["margin_gap", "d_w1", "d_w2", "d_w4"]
FULL = PASSTHROUGH + ["d_w1_up", "gulf_gap", "crude_gap", "d_c1", "d_c4"]
MODELS = {"ar": AR, "passthrough": PASSTHROUGH, "full": FULL}


def weekly_before_monday(daily: pd.Series, mondays: pd.DatetimeIndex) -> pd.Series:
    """Last close (normally Friday) of the week before each Monday."""
    w = daily.resample("W-SUN").last()
    w.index = w.index + pd.Timedelta(days=1)
    return w.reindex(mondays).ffill()


def load(refresh: bool) -> pd.DataFrame:
    retail = fred("GASREGW", refresh)
    df = pd.DataFrame({"retail": retail})
    df["ny"] = weekly_before_monday(fred("DGASNYH", refresh), df.index)
    df["gulf"] = weekly_before_monday(fred("DGASUSGULF", refresh), df.index)
    df["crude"] = weekly_before_monday(fred("DCOILWTICO", refresh), df.index) / 42  # $/gallon
    return df.loc[TRAIN_START:].copy()


def features(df: pd.DataFrame, h: int) -> pd.DataFrame:
    r, w, c = df["retail"], df["ny"], df["crude"]
    f = pd.DataFrame(index=df.index)
    f["d_r1"] = r.diff(1)
    f["d_r2"] = r.shift(1).diff(1)
    for name, upstream in (("margin_gap", w), ("gulf_gap", df["gulf"]), ("crude_gap", c)):
        margin = r - upstream
        f[name] = margin - margin.rolling(52).mean()
    f["d_w1"] = w.diff(1)
    f["d_w2"] = w.shift(1).diff(1)
    f["d_w4"] = w.diff(4)
    f["d_w1_up"] = f["d_w1"].clip(lower=0)
    f["d_c1"] = c.diff(1)
    f["d_c4"] = c.diff(4)
    week = (df.index + pd.Timedelta(weeks=h)).day_of_year / 365.25 * 2 * np.pi
    for k in (1, 2):
        f[f"sin{k}"] = np.sin(k * week)
        f[f"cos{k}"] = np.cos(k * week)
    return f


def backtest(df: pd.DataFrame, h: int) -> pd.DataFrame:
    feats = features(df, h)
    target = (df["retail"].shift(-h) - df["retail"]).to_numpy()
    X = {m: feats[cols].to_numpy() for m, cols in MODELS.items()}
    ok = ~np.isnan(feats.to_numpy()).any(axis=1)
    rows = []
    for i in np.flatnonzero((df.index >= TEST_START) & ok):
        if i + h >= len(df):
            break
        train = ok & (np.arange(len(df)) <= i - h)  # outcomes already known at i
        now = df["retail"].iloc[i]
        row = {"origin": df.index[i], "target_date": df.index[i + h], "h": h,
               "now": now, "actual": df["retail"].iloc[i + h], "naive": now}
        for m in MODELS:
            row[m] = now + fit_predict(X[m], target, train, i, ALPHA)
        rows.append(row)
    return pd.DataFrame(rows)


def forecast(df: pd.DataFrame, h: int, model: str) -> float:
    feats = features(df, h)
    target = (df["retail"].shift(-h) - df["retail"]).to_numpy()
    X = feats[MODELS[model]].to_numpy()
    train = ~np.isnan(feats.to_numpy()).any(axis=1) & ~np.isnan(target)
    return df["retail"].iloc[-1] + fit_predict(X, target, train, len(df) - 1, ALPHA)


def main() -> None:
    df = load(refresh="--refresh" in sys.argv)
    last = df.index[-1]
    print(f"Gas: {len(df)} weeks to {last:%d %b %Y}, latest ${df['retail'].iloc[-1]:.3f}/gallon\n")
    pd.set_option("display.float_format", "{:.3f}".format)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    names = ["naive", *MODELS]
    all_preds = []
    for h in HORIZONS:
        preds = backtest(df, h)
        all_preds.append(preds)
        print(f"=== {h} week(s) ahead, {TEST_START[:4]} to now (n={len(preds)}) ===")
        print(score(preds, names), "\n")
    all_preds = pd.concat(all_preds, ignore_index=True)
    all_preds.to_csv(ROOT / "data" / "gas_backtest.csv", index=False)

    best = "full"
    print(f"=== Forecast ({best} model) ===")
    print(f"{'week of':14s} {'forecast':>9s} {'80% range':>16s}")
    for h in HORIZONS:
        point = forecast(df, h, best)
        past = all_preds[all_preds.h == h]
        lo, hi = point + (past["actual"] - past[best]).quantile([0.1, 0.9])
        week = last + pd.Timedelta(weeks=h)
        print(f"{week:%d %b %Y}".ljust(14) + f" {point:9.2f} {f'{lo:.2f} to {hi:.2f}':>16s}")


if __name__ == "__main__":
    main()
