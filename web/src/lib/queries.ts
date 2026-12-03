import "server-only";
import { connection } from "next/server";
import postgres from "postgres";
import type { ProductId } from "./products";
import type { Accuracy, Forecast, PastForecast, Point } from "./types";

const globals = globalThis as { sql?: postgres.Sql };

async function db() {
  await connection(); // always read at request time, never during the build
  if (!process.env.DATABASE_URL) throw new Error("DATABASE_URL is not set");
  // Kept on globalThis so hot reloads in development reuse one connection pool.
  return (globals.sql ??= postgres(process.env.DATABASE_URL));
}

/** The retail price ("price") and every cost, by series id. */
export async function getSeries(product: ProductId): Promise<Record<string, Point[]>> {
  const sql = await db();
  const rows = await sql<{ series: string; points: Point[] }[]>`
    select series, json_agg(json_build_object('date', date, 'value', value) order by date) as points
    from observations
    where product = ${product}
    group by series`;
  return Object.fromEntries(rows.map((r) => [r.series, r.points]));
}

export async function getPrices(product: ProductId, from: string): Promise<Point[]> {
  const sql = await db();
  return sql<Point[]>`
    select date::text, value
    from observations
    where product = ${product} and series = 'price' and date::text >= ${from}
    order by observations.date`;
}

export async function getForecast(product: ProductId): Promise<Forecast[]> {
  const sql = await db();
  return sql<Forecast[]>`
    select target::text as date, price as value, low, high
    from forecasts
    where product = ${product}
      and origin = (select max(origin) from forecasts where product = ${product})
    order by target`;
}

/** Backtest error of every model, against assuming no change over the same dates. */
export async function getAccuracy(product: ProductId): Promise<Accuracy[]> {
  const sql = await db();
  return sql<Accuracy[]>`
    select b.horizon, b.model, count(*)::int as forecasts,
      b.model = (select model from forecasts where product = ${product}
                 order by origin desc limit 1) as current,
      avg(abs(b.price - b.actual)) as error,
      avg(abs(n.price - n.actual)) as "naiveError"
    from backtests b
    join backtests n on n.product = b.product and n.origin = b.origin
      and n.horizon = b.horizon and n.model = 'naive'
    where b.product = ${product} and b.model <> 'naive'
    group by b.horizon, b.model
    order by b.horizon, avg(abs(b.price - b.actual)) / avg(abs(n.price - n.actual))`;
}

/** What the current model would have forecast for each past date. */
export async function getPastForecasts(product: ProductId): Promise<PastForecast[]> {
  const sql = await db();
  return sql<PastForecast[]>`
    select horizon, target::text as date, price as value, actual
    from backtests
    where product = ${product}
      and model = (select model from forecasts where product = ${product}
                   order by origin desc limit 1)
    order by horizon, target`;
}
