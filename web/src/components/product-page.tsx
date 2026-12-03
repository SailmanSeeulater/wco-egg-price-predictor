import Link from "next/link";
import { Suspense } from "react";
import { count, dollars, formatDate } from "@/lib/format";
import { PRODUCTS, type Product, type ProductId } from "@/lib/products";
import { getAccuracy, getForecast, getPastForecasts, getSeries } from "@/lib/queries";
import { Charts } from "./charts";
import { RerunButton } from "./rerun-button";
import { ThemePicker } from "./theme-picker";

export function ProductPage({ id }: { id: ProductId }) {
  return (
    <main>
      <header>
        <nav aria-label="Products">
          {Object.entries(PRODUCTS).map(([key, p]) => (
            <Link key={key} href={p.path} aria-current={key === id ? "page" : undefined}>
              {p.name}
            </Link>
          ))}
        </nav>
        <div className="actions">
          <RerunButton />
          <ThemePicker />
        </div>
      </header>
      <h1>{PRODUCTS[id].question}</h1>
      <Suspense fallback={<p className="loading">Loading prices…</p>}>
        <Outlook id={id} />
      </Suspense>
    </main>
  );
}

async function Outlook({ id }: { id: ProductId }) {
  const product: Product = PRODUCTS[id];
  const { period } = product;
  const [series, forecast, past, accuracy] = await Promise.all([
    getSeries(id),
    getForecast(id),
    getPastForecasts(id),
    getAccuracy(id),
  ]);
  const latest = series.price.at(-1)!;
  const ahead = forecast[product.headline];
  const on = period === "week" ? "the week of " : "";

  return (
    <>
      <section className="hero">
        <p className="figure">{dollars(ahead.value)}</p>
        <p>
          Forecast for {on}
          {formatDate(ahead.date, period)}, likely between {dollars(ahead.low)} and{" "}
          {dollars(ahead.high)}. The latest published US average is {dollars(latest.value)}, for {on}
          {formatDate(latest.date, period)}.
        </p>
      </section>

      <Charts id={id} series={series} forecast={forecast} past={past} accuracy={accuracy}>
        <section className="next">
          <h2>Next {count(forecast.length, period)}</h2>
          <table>
            <thead>
              <tr>
                <th scope="col">{period === "week" ? "Week of" : "Month"}</th>
                <th scope="col">Forecast</th>
                <th scope="col">Likely range</th>
              </tr>
            </thead>
            <tbody>
              {forecast.map((f) => (
                <tr key={f.date}>
                  <th scope="row">{formatDate(f.date, period)}</th>
                  <td>{dollars(f.value)}</td>
                  <td>
                    {dollars(f.low)} – {dollars(f.high)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="note">In tests on past prices, 8 in 10 landed within this range.</p>
        </section>
      </Charts>
      <footer className="note">{product.source}</footer>
    </>
  );
}
