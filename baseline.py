"""Backtest baseline forecasts for the US retail egg price ($/dozen, monthly).

Every forecast is made from an origin month t using only data through t, and is
scored against the actual price h months later. Models are refit at each origin
on an expanding window, so nothing from the future leaks into a forecast.

Models
  naive           price stays where it is
  seasonal_naive  price equals the same month one year earlier
  naive_seasonal  current price adjusted by the usual seasonal move over h months
  ar              ridge regression on the price's own recent history + season
  ar_drivers      the same plus lagged corn (feed) and diesel (transport) changes
  ar_wholesale    ar plus the wholesale egg price (moves first when supply is hit)
  ar_easter       ar_wholesale plus where the pre-Easter buying weeks fall (Easter
                  moves between March and April, which month averages miss)
  ar_trends       ar_wholesale plus Google search interest in "eggs" versus the
                  same month a year earlier (hand-exported file, from 2004)
  ar_news         ar_wholesale plus public attention to bird flu (Wikipedia
                  pageviews, from 2015 only, so it trains on a much shorter history)
"""

from pathlib import Path

import numpy as np
from dateutil.easter import easter
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
HORIZONS = (1, 3, 6)
TRAIN_START = "1995-01-01"  # diesel series begins in 1994
TEST_START = "2010-01-01"
MIN_TRAIN = 120
MIN_TRAIN_NEWS = 48  # attention data starts mid-2015
MIN_TRAIN_TRENDS = 60  # search data starts 2004
SHORT_HISTORY = {"ar_news": MIN_TRAIN_NEWS, "ar_trends": MIN_TRAIN_TRENDS}

OWN_FEATURES = ["chg1", "chg3", "gap12"]
DRIVER_FEATURES = ["corn_chg3", "corn_chg6", "diesel_chg3", "diesel_chg6"]
WHOLESALE_FEATURES = ["wholesale_chg1", "wholesale_chg3", "margin_gap"]
NEWS_FEATURES = ["attn_gap", "attn_chg1"]
EASTER_FEATURES = ["easter_now", "easter_target"]
TRENDS_FEATURES = ["search_yoy", "search_yoy_chg1"]
EASTER_RUNUP_DAYS = 21
BASE_FEATURES = OWN_FEATURES + DRIVER_FEATURES + WHOLESALE_FEATURES
MODELS = {
    "ar": OWN_FEATURES,
    "ar_drivers": OWN_FEATURES + DRIVER_FEATURES,
    "ar_wholesale": OWN_FEATURES + WHOLESALE_FEATURES,
    "ar_easter": OWN_FEATURES + WHOLESALE_FEATURES + EASTER_FEATURES,
    "ar_trends": OWN_FEATURES + WHOLESALE_FEATURES + TRENDS_FEATURES,
    "ar_news": OWN_FEATURES + WHOLESALE_FEATURES + NEWS_FEATURES,
}
INPUTS = ("eggs", "corn", "diesel", "wholesale", "attention", "trends")


def load() -> pd.DataFrame:
    frames = []
    for name in INPUTS:
        s = pd.read_csv(RAW / f"{name}.csv", index_col=0, parse_dates=True).iloc[:, 0]
        frames.append(pd.to_numeric(s, errors="coerce").rename(name))
    df = pd.concat(frames, axis=1).asfreq("MS")
    df = df.loc[: df["eggs"].last_valid_index()]
    # A missing month (e.g. Oct 2025, no BLS collection) is carried forward for
    # use as a model input, but is never used as a target or scored.
    df["eggs_observed"] = df["eggs"].notna()
    return df.assign(**{c: df[c].ffill() for c in INPUTS if c not in ("attention", "trends")})


def features(df: pd.DataFrame) -> pd.DataFrame:
    lp = np.log(df["eggs"])
    f = pd.DataFrame(index=df.index)
    f["chg1"] = lp.diff(1)
    f["chg3"] = lp.diff(3)
    # Distance from the 12-month average: egg price spikes tend to revert.
    f["gap12"] = lp - lp.rolling(12).mean()
    for name in ("corn", "diesel"):
        ld = np.log(df[name])
        f[f"{name}_chg3"] = ld.diff(3)
        f[f"{name}_chg6"] = ld.diff(6)
    lw = np.log(df["wholesale"])
    f["wholesale_chg1"] = lw.diff(1)
    f["wholesale_chg3"] = lw.diff(3)
    # Wholesale relative to retail, against its 2-year norm: when wholesale has
    # jumped and retail has not caught up yet, retail usually follows.
    spread = lw - lp
    f["margin_gap"] = spread - spread.rolling(24).mean()
    la = np.log(df["attention"])
    f["attn_gap"] = la - la.rolling(6).mean()  # attention against its recent norm
    f["attn_chg1"] = la.diff(1)
    # Year-over-year removes the Easter spike and is unaffected by how Google
    # rescales the index, so no future information leaks in through the scaling.
    ls = np.log(df["trends"])
    f["search_yoy"] = ls.diff(12)
    f["search_yoy_chg1"] = f["search_yoy"].diff(1)
    return f


def easter_share(months: pd.DatetimeIndex) -> np.ndarray:
    """Fraction of the 21-day pre-Easter buying window that falls in each month."""
    out = np.zeros(len(months))
    for k, m in enumerate(months):
        end = pd.Timestamp(easter(m.year))  # window is the 21 days up to Easter Sunday
        days = pd.date_range(end - pd.Timedelta(days=EASTER_RUNUP_DAYS - 1), end)
        out[k] = ((days.year == m.year) & (days.month == m.month)).mean()
    return out


def month_dummies(months: pd.Index) -> np.ndarray:
    return np.eye(12)[np.asarray(months) - 1][:, 1:]


def backtest(df: pd.DataFrame, h: int) -> pd.DataFrame:
    lp = np.log(df["eggs"])
    feats = features(df).assign(
        easter_now=easter_share(df.index),
        easter_target=easter_share(df.index + pd.DateOffset(months=h)),
    )
    target = lp.shift(-h) - lp  # log change over the next h months
    target_ok = df["eggs_observed"].shift(-h, fill_value=False) & df["eggs_observed"]
    target_month = (df.index + pd.DateOffset(months=h)).month

    rows = []
    for t in df.index[df.index >= TEST_START]:
        if not target_ok.loc[t]:
            continue
        # Training rows are origins whose outcome is already known at t.
        known = (df.index >= TRAIN_START) & (df.index <= t - pd.DateOffset(months=h))
        usable = known & target_ok.to_numpy()
        train = usable & feats[BASE_FEATURES].notna().all(axis=1).to_numpy()
        if train.sum() < MIN_TRAIN:
            continue
        i = df.index.get_loc(t)
        now = df["eggs"].iloc[i]
        tm = target_month[i]

        seasonal_move = target[train][target_month[train] == tm].mean()
        preds = {
            "naive": now,
            "seasonal_naive": df["eggs"].iloc[i + h - 12],
            "naive_seasonal": now * np.exp(seasonal_move),
        }
        for label, cols in MODELS.items():
            X = np.hstack([feats[cols].to_numpy(), month_dummies(target_month)])
            fit_rows = usable & ~np.isnan(X).any(axis=1)
            need = SHORT_HISTORY.get(label, MIN_TRAIN)
            if fit_rows.sum() < need or np.isnan(X[i]).any():
                preds[label] = np.nan
                continue
            model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
            model.fit(X[fit_rows], target[fit_rows])
            preds[label] = now * np.exp(model.predict(X[[i]])[0])

        rows.append({"origin": t, "target_date": df.index[i + h], "h": h,
                     "actual": df["eggs"].iloc[i + h], **preds})
    return pd.DataFrame(rows)


def score(preds: pd.DataFrame) -> pd.DataFrame:
    models = [c for c in preds.columns if c not in ("origin", "target_date", "h", "actual")]
    models = [m for m in models if preds[m].notna().all()]  # same forecasts for every model
    err = preds[models].sub(preds["actual"], axis=0).abs()
    out = pd.DataFrame({
        "mae_usd": err.mean(),
        "mape_pct": err.div(preds["actual"], axis=0).mean() * 100,
    })
    out["vs_naive"] = out["mae_usd"] / out.loc["naive", "mae_usd"]  # below 1 beats naive
    return out


def main() -> None:
    df = load()
    print(f"Egg prices {df.index[0]:%Y-%m} to {df.index[-1]:%Y-%m}, "
          f"latest ${df['eggs'].iloc[-1]:.2f}/dozen\n")
    all_preds = pd.concat([backtest(df, h) for h in HORIZONS], ignore_index=True)
    out = ROOT / "data" / "backtest_predictions.csv"
    all_preds.to_csv(out, index=False)

    pd.set_option("display.float_format", "{:.3f}".format)
    for label, subset in (
        (f"All forecasts from {TEST_START[:4]}", all_preds),
        ("Calm years (targets 2010-2021, excluding 2015)",
         all_preds[(all_preds.target_date < "2022") & (all_preds.target_date.dt.year != 2015)]),
        ("Bird-flu shock years (targets 2015 and 2022 onward)",
         all_preds[(all_preds.target_date >= "2022") | (all_preds.target_date.dt.year == 2015)]),
        ("Months where the search model has a forecast", all_preds[all_preds.ar_trends.notna()]),
        ("Bird-flu shock years, search model",
         all_preds[all_preds.ar_trends.notna()
                   & ((all_preds.target_date >= "2022") | (all_preds.target_date.dt.year == 2015))]),
        ("Months where the news model has a forecast", all_preds[all_preds.ar_news.notna()]),
    ):
        print(f"=== {label} ===")
        for h in HORIZONS:
            p = subset[subset.h == h]
            print(f"\n{h}-month ahead (n={len(p)})")
            print(score(p))
        print()
    print(f"Per-forecast predictions saved to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
