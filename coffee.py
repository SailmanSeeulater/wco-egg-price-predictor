"""US retail coffee price (monthly): backtest and forecast.

The $/lb ground-roast series has long gaps (2008-09, 2018-19), so the model is
fitted on the BLS consumer price index for coffee, which is complete, and
forecasts are converted to $/lb using the latest month where both exist.

Every forecast is made from month t using data through t and scored against the
index h months later. Models are refit each month on an expanding window.

Models
  naive             price stays where it is
  ar                the retail price's own recent history
  ar_beans          ar + arabica and robusta bean prices (how far beans have
                    moved ahead of retail) + the Brazilian real
  ar_beans_weather  ar_beans + frost and rainfall in Brazil's main arabica
                    region (Sul de Minas) over the past 12 months

Run with --refresh to re-download the data.
"""

import json
import sys
from urllib.request import urlopen

import numpy as np
import pandas as pd

from common import RAW, ROOT, fit_predict, fred, score

HORIZONS = (1, 3, 6)  # months
TRAIN_START = "1996-01-01"  # Brazilian real series begins 1995
TEST_START = "2010-01-01"
MIN_TRAIN = 120
ALPHA = 10.0
FROST_BELOW_C = 4.0  # grid-cell minimum; field frost occurs at about this reading

AR = ["chg1", "chg3", "gap12"]
BEANS = AR + ["bean_chg3", "bean_chg6", "bean_chg12", "bean_gap", "robusta_chg6", "brl_chg6"]
WEATHER = BEANS + ["frost12", "rain12"]
MODELS = {"ar": AR, "ar_beans": BEANS, "ar_beans_weather": WEATHER}

# Varginha, Sul de Minas: centre of Brazil's arabica belt.
WEATHER_URL = ("https://archive-api.open-meteo.com/v1/archive?latitude=-21.55&longitude=-45.43"
               "&start_date=1990-01-01&end_date={end}"
               "&daily=temperature_2m_min,precipitation_sum&timezone=America%2FSao_Paulo")


def brazil_weather(refresh: bool) -> pd.DataFrame:
    path = RAW / "brazil_weather.json"
    if refresh or not path.exists():
        end = (pd.Timestamp.today().normalize() - pd.Timedelta(days=7)).date()
        with urlopen(WEATHER_URL.format(end=end), timeout=120) as resp:
            path.write_bytes(resp.read())
    daily = pd.DataFrame(json.loads(path.read_text())["daily"])
    daily.index = pd.to_datetime(daily.pop("time"))
    daily = daily.dropna()
    return pd.DataFrame({
        "tmin": daily["temperature_2m_min"].resample("MS").min(),
        "rain": daily["precipitation_sum"].resample("MS").sum(),
    })


def load(refresh: bool) -> pd.DataFrame:
    index = fred("CUUR0000SEFP01", refresh)
    df = pd.DataFrame({"index": index}).asfreq("MS")
    df["observed"] = df["index"].notna()
    df["index"] = df["index"].ffill()  # a missing month is an input only, never scored
    df["usd_per_lb"] = fred("APU0000717311", refresh)
    df["arabica"] = fred("PCOFFOTMUSDM", refresh)
    df["robusta"] = fred("PCOFFROBUSDM", refresh)
    df["brl"] = fred("DEXBZUS", refresh).resample("MS").mean()
    df = df.join(brazil_weather(refresh))
    for c in ("arabica", "robusta", "brl", "tmin", "rain"):
        df[c] = df[c].ffill()
    return df.loc["1992-01-01":].copy()


def features(df: pd.DataFrame) -> pd.DataFrame:
    lp = np.log(df["index"])
    la = np.log(df["arabica"])
    f = pd.DataFrame(index=df.index)
    f["chg1"] = lp.diff(1)
    f["chg3"] = lp.diff(3)
    f["gap12"] = lp - lp.rolling(12).mean()
    f["bean_chg3"] = la.diff(3)
    f["bean_chg6"] = la.diff(6)
    f["bean_chg12"] = la.diff(12)
    # Beans relative to retail against the 3-year norm: positive means bean costs
    # have risen and shelf prices have not caught up yet.
    spread = la - lp
    f["bean_gap"] = spread - spread.rolling(36).mean()
    f["robusta_chg6"] = np.log(df["robusta"]).diff(6)
    f["brl_chg6"] = np.log(df["brl"]).diff(6)
    # Degrees below the frost threshold at the coldest point of the past year.
    f["frost12"] = (FROST_BELOW_C - df["tmin"].rolling(12).min()).clip(lower=0)
    # Past-year rainfall against the average of all earlier years (no look-ahead).
    rain12 = df["rain"].rolling(12).sum()
    f["rain12"] = np.log(rain12 / rain12.expanding(min_periods=36).mean())
    return f


def design(df: pd.DataFrame, h: int):
    lp = np.log(df["index"])
    feats = features(df)
    target = (lp.shift(-h) - lp).to_numpy()
    scored = (df["observed"].shift(-h, fill_value=False) & df["observed"]).to_numpy()
    ok = ~np.isnan(feats.to_numpy()).any(axis=1) & (df.index >= TRAIN_START)
    return feats, target, scored, ok


def backtest(df: pd.DataFrame, h: int) -> pd.DataFrame:
    feats, target, scored, ok = design(df, h)
    X = {m: feats[cols].to_numpy() for m, cols in MODELS.items()}
    rows = []
    for i in np.flatnonzero((df.index >= TEST_START) & ok & scored):
        train = ok & scored & (np.arange(len(df)) <= i - h)  # outcomes known at i
        if train.sum() < MIN_TRAIN:
            continue
        now = df["index"].iloc[i]
        row = {"origin": df.index[i], "target_date": df.index[i + h], "h": h,
               "now": now, "actual": df["index"].iloc[i + h], "naive": now}
        for m in MODELS:
            row[m] = now * np.exp(fit_predict(X[m], target, train, i, ALPHA))
        rows.append(row)
    return pd.DataFrame(rows)


def forecast(df: pd.DataFrame, h: int, model: str) -> float:
    """Predicted price h months ahead, as a ratio to the latest price."""
    feats, target, scored, ok = design(df, h)
    X = feats[MODELS[model]].to_numpy()
    return float(np.exp(fit_predict(X, target, ok & scored, len(df) - 1, ALPHA)))


def main() -> None:
    df = load(refresh="--refresh" in sys.argv)
    df = df.loc[: df.index[df["observed"]][-1]]
    last = df.index[-1]
    price = df["usd_per_lb"].dropna()
    usd_now = price.iloc[-1] * df["index"].iloc[-1] / df["index"].loc[price.index[-1]]
    print(f"Coffee: data to {last:%b %Y}, latest ${usd_now:.2f}/lb (ground roast)\n")
    pd.set_option("display.float_format", "{:.3f}".format)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    names = ["naive", *MODELS]
    all_preds = []
    for h in HORIZONS:
        preds = backtest(df, h)
        all_preds.append(preds)
        print(f"=== {h} month(s) ahead, {TEST_START[:4]} to now (n={len(preds)}) ===")
        table = score(preds, names)
        table["avg_error"] = table["avg_error_pct"] / 100 * usd_now  # in today's $/lb
        print(table.rename(columns={"avg_error": "avg_error_usd_today"}), "\n")
    all_preds = pd.concat(all_preds, ignore_index=True)
    all_preds.to_csv(ROOT / "data" / "coffee_backtest.csv", index=False)

    best = "ar_beans"
    print(f"=== Forecast ({best} model), $/lb ===")
    print(f"{'month':15s} {'forecast':>9s} {'80% range':>16s}")
    for h in HORIZONS:
        point = usd_now * forecast(df, h, best)
        past = all_preds[all_preds.h == h]
        lo, hi = point * np.exp(np.log(past["actual"] / past[best]).quantile([0.1, 0.9]))
        month = last + pd.DateOffset(months=h)
        print(f"{month:%B %Y}".ljust(15) + f" {point:9.2f} {f'{lo:.2f} to {hi:.2f}':>16s}")


if __name__ == "__main__":
    main()
