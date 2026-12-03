"""Backtest and forecast eggs, coffee and gas, and save the results to the database.

The models live in baseline.py, coffee.py and gas.py. The low/high range around a
forecast is the middle 80% of the same model's past errors at the same horizon.

Run with --refresh to download new prices first.
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg

import baseline
import coffee
import fetch
import forecast
import gas

# Every product returns: prices and costs by date, backtests, forecasts.
Result = tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]


def evaluate(horizons, shown, backtest, predict, model, target, ratio=True):
    """Backtest every horizon, and forecast with a range taken from the backtest errors."""
    past, rows = {h: backtest(h) for h in horizons}, []
    for h in horizons:
        price, actual, predicted = predict(h), past[h]["actual"], past[h][model]
        if ratio:
            low, high = price * np.exp(np.log(actual / predicted).quantile([0.1, 0.9]))
        else:
            low, high = price + (actual - predicted).quantile([0.1, 0.9])
        rows.append((target(0), h, model, target(h), price, low, high))
    columns = ["origin", "horizon", "model", "target", "price", "low", "high"]
    return pd.concat([past[h] for h in shown]), pd.DataFrame(rows, columns=columns)


def run_eggs(refresh: bool) -> Result:
    if refresh:
        fetch.main()
    df = baseline.load()
    backtests, forecasts = evaluate(
        range(1, 7), baseline.HORIZONS,
        backtest=lambda h: baseline.backtest(df, h),
        predict=lambda h: forecast.predict(df, h),
        model=forecast.MODEL,
        target=lambda h: df.index[-1] + pd.DateOffset(months=h),
    )
    prices = df[["wholesale", "corn", "diesel"]].assign(price=df["eggs"].where(df["eggs_observed"]))
    return prices, backtests, forecasts


def run_coffee(refresh: bool) -> Result:
    df = coffee.load(refresh)
    df = df.loc[: df.index[df["observed"]][-1]]
    # The model works on the coffee price index; convert it at the latest $/lb price.
    usd = df["usd_per_lb"].dropna()
    per_point = usd.iloc[-1] / df["index"].loc[usd.index[-1]]
    in_dollars = ["now", "actual", "naive", *coffee.MODELS]

    def backtest(h: int) -> pd.DataFrame:
        past = coffee.backtest(df, h)
        past[in_dollars] *= per_point
        return past

    backtests, forecasts = evaluate(
        range(1, 7), coffee.HORIZONS,
        backtest=backtest,
        predict=lambda h: df["index"].iloc[-1] * per_point * coffee.forecast(df, h, "ar_beans"),
        model="ar_beans",
        target=lambda h: df.index[-1] + pd.DateOffset(months=h),
    )
    return df[["arabica", "robusta", "brl"]].assign(price=df["usd_per_lb"]), backtests, forecasts


def run_gas(refresh: bool) -> Result:
    df = gas.load(refresh)
    backtests, forecasts = evaluate(
        range(1, 5), gas.HORIZONS,
        backtest=lambda h: gas.backtest(df, h),
        predict=lambda h: gas.forecast(df, h, "full"),
        model="full",
        target=lambda h: df.index[-1] + pd.Timedelta(weeks=h),
        ratio=False,
    )
    return df[["ny", "gulf", "crude"]].assign(price=df["retail"]), backtests, forecasts


def save(conn: psycopg.Connection, product: str, result: Result) -> None:
    prices, backtests, forecasts = result
    observations = prices.rename_axis("date").reset_index().melt("date", var_name="series")
    backtests = backtests.drop(columns="now", errors="ignore").melt(
        ["origin", "target_date", "h", "actual"], var_name="model", value_name="price"
    )
    with conn.cursor() as cur:
        # Published figures get revised and backtests rerun, so replace both outright.
        # Forecasts from earlier dates stay as they were predicted.
        cur.execute("delete from observations where product = %s", (product,))
        cur.execute("delete from backtests where product = %s", (product,))
        cur.execute("delete from forecasts where product = %s and origin = %s",
                    (product, forecasts["origin"].iloc[0]))
        for table, columns, rows in (
            ("observations", "series, date, value", observations[["series", "date", "value"]]),
            ("backtests", "origin, target, horizon, actual, model, price", backtests),
            ("forecasts", "origin, horizon, model, target, price, low, high", forecasts),
        ):
            with cur.copy(f"copy {table} (product, {columns}) from stdin") as copy:
                for row in rows.dropna().itertuples(index=False):
                    copy.write_row((product, *row))


def main() -> None:
    refresh = "--refresh" in sys.argv
    runs = {"eggs": run_eggs, "coffee": run_coffee, "gas": run_gas}
    with ProcessPoolExecutor() as pool:
        jobs = {product: pool.submit(run, refresh) for product, run in runs.items()}
        results = {product: job.result() for product, job in jobs.items()}
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute((Path(__file__).parent / "schema.sql").read_text())
        for product, result in results.items():
            save(conn, product, result)
    for product, (_, backtests, forecasts) in results.items():
        print(f"{product}: {len(backtests)} backtests, {len(forecasts)} forecasts "
              f"from {forecasts['origin'].iloc[0]:%Y-%m-%d}")


if __name__ == "__main__":
    main()
