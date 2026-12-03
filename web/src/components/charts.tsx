"use client";

import { useState } from "react";
import { count, decimal, dollars, formatDate, whole } from "@/lib/format";
import { PRODUCTS, type Product, type ProductId } from "@/lib/products";
import type { Accuracy, Forecast, PastForecast, Point } from "@/lib/types";
import { Choice } from "./choice";
import { Heatmap } from "./heatmap";
import { LineChart } from "./line-chart";
import { ModelTable } from "./model-table";

const RANGES = [
  { label: "2 years", value: 2 },
  { label: "5 years", value: 5 },
  { label: "10 years", value: 10 },
  { label: "All", value: 1000 },
];

/** Rescales both series so their first shared date is 100. */
function indexed(a: Point[], b: Point[]) {
  const start = a[0].date > b[0].date ? a[0].date : b[0].date;
  return [a, b].map((points) => {
    const shown = points.filter((p) => p.date >= start);
    return shown.map((p) => ({ date: p.date, value: (p.value / shown[0].value) * 100 }));
  });
}

type Props = {
  id: ProductId;
  series: Record<string, Point[]>;
  forecast: Forecast[];
  past: PastForecast[];
  accuracy: Accuracy[];
  /** Shown straight after the price chart. */
  children: React.ReactNode;
};

export function Charts({ id, series, forecast, past, accuracy, children }: Props) {
  const product: Product = PRODUCTS[id];
  const { period, compare } = product;
  const horizons = [...new Set(accuracy.map((a) => a.horizon))];

  const [years, setYears] = useState(5);
  const [view, setView] = useState("time");
  const [horizon, setHorizon] = useState(horizons[1]);

  const latest = series.price.at(-1)!.date;
  const from = `${String(Number(latest.slice(0, 4)) - years).padStart(4, "0")}${latest.slice(4)}`;
  const inRange = <T extends Point>(points: T[]) =>
    years === 1000 ? points : points.filter((p) => p.date >= from);

  const prices = inRange(series.price);
  const [retailIndex, costIndex] = indexed(prices, inRange(series[compare.id]));
  const pastForecasts = inRange(past.filter((p) => p.horizon === horizon));

  const costs = product.costs.map((c) => ({
    ...c,
    points: series[c.id],
    format: c.format ? { dollars, decimal }[c.format] : whole,
  }));
  const columns = [{ id: "price", label: "Retail price", points: series.price, format: dollars }, ...costs];
  const values = columns.map((c) => new Map(c.points.map((p) => [p.date, p.value])));

  return (
    <>
      <div className="controls">
        <Choice legend="Time range" options={RANGES} value={years} onChange={setYears} />
        <Choice
          legend="Chart"
          options={[
            { label: "Over time", value: "time" },
            { label: "By month", value: "months" },
            { label: compare.view, value: "compare" },
          ]}
          value={view}
          onChange={setView}
        />
      </div>

      <section>
        <div className="chart-head">
          <h2>{product.chartTitle}</h2>
          {view === "time" && (
            <ul className="legend">
              <li className="key actual">Actual</li>
              <li className="key forecast">Forecast</li>
              <li className="key area">Likely range</li>
            </ul>
          )}
          {view === "months" && <p className="note">Dollars. Stronger color means a higher price.</p>}
          {view === "compare" && (
            <ul className="legend">
              <li className="key actual">Retail</li>
              <li className="key cost">{compare.label}</li>
            </ul>
          )}
        </div>
        {view === "time" && (
          <LineChart
            label={product.chartTitle}
            lines={[{ label: "Actual", tone: "actual", points: prices }]}
            forecast={forecast}
            format={dollars}
            period={period}
            height={320}
          />
        )}
        {view === "months" && <Heatmap points={prices} />}
        {view === "compare" && (
          <>
            <LineChart
              label={`Retail price and ${compare.label.toLowerCase()}`}
              lines={[
                { label: "Retail", tone: "actual", points: retailIndex },
                { label: compare.label, tone: "cost", points: costIndex },
              ]}
              format={whole}
              period={period}
              height={320}
            />
            <p className="note">
              Both prices are set to 100 in {formatDate(retailIndex[0].date, "month")}.
            </p>
          </>
        )}
      </section>

      {children}

      <section>
        <h2>Costs behind the price</h2>
        <p className="note">{product.costsNote}</p>
        <div className="drivers">
          {costs.map((c) => (
            <div key={c.id}>
              <h3>
                {c.label} <span>{c.unit}</span>
              </h3>
              <LineChart
                label={c.label}
                lines={[{ label: c.label, tone: "actual", points: inRange(c.points) }]}
                format={c.format}
                period={period}
                height={150}
              />
            </div>
          ))}
        </div>
        <details>
          <summary>Show prices and costs as a table</summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th scope="col">{period === "week" ? "Week of" : "Month"}</th>
                  {columns.map((c) => (
                    <th scope="col" key={c.id}>
                      {c.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {prices.toReversed().map(({ date }) => (
                  <tr key={date}>
                    <th scope="row">{formatDate(date, period, "short")}</th>
                    {columns.map((c, i) => {
                      const value = values[i].get(date);
                      return <td key={c.id}>{value === undefined ? "–" : c.format(value)}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>

      <section>
        <h2>How past forecasts did</h2>
        <div className="controls">
          <Choice
            legend="How far ahead"
            options={horizons.map((h) => ({ label: `${count(h, period)} ahead`, value: h }))}
            value={horizon}
            onChange={setHorizon}
          />
          <ul className="legend">
            <li className="key actual">Actual</li>
            <li className="key forecast">Forecast</li>
          </ul>
        </div>
        <LineChart
          label="Past forecasts and actual prices"
          lines={[
            {
              label: "Actual",
              tone: "actual",
              points: pastForecasts.map((p) => ({ date: p.date, value: p.actual })),
            },
            { label: "Forecast", tone: "forecast", points: pastForecasts },
          ]}
          format={dollars}
          period={period}
          height={280}
        />
        <ModelTable
          models={accuracy.filter((a) => a.horizon === horizon)}
          period={period}
          note={product.accuracyNote}
        />
      </section>
    </>
  );
}
