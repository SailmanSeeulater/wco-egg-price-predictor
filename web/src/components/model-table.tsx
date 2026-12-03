import { cents } from "@/lib/format";
import type { Product } from "@/lib/products";
import type { Accuracy } from "@/lib/types";

/** What each model looks at. Models not listed show their own name. */
const NAMES: Record<string, string> = {
  seasonal_naive: "Same month last year",
  naive_seasonal: "Usual seasonal change",
  ar: "Past prices",
  ar_drivers: "Past prices, corn, diesel",
  ar_wholesale: "Past and wholesale prices",
  ar_easter: "Wholesale and Easter dates",
  ar_trends: "Wholesale and egg searches",
  ar_news: "Wholesale and bird flu interest",
  ar_beans: "Bean prices, exchange rate",
  ar_beans_weather: "Beans and Brazil weather",
  passthrough: "Wholesale gas",
  full: "Wholesale gas and crude oil",
};

type Props = { models: Accuracy[]; period: Product["period"]; note: string };

export function ModelTable({ models, period, note }: Props) {
  const max = Math.max(...models.flatMap((m) => [m.error, m.naiveError]));
  const width = (value: number) => `${(value / max) * 100}%`;

  return (
    <>
      <h3 className="models-title">Every model in the baseline, best first</h3>
      <table className="models">
        <thead>
          <tr>
            <th scope="col">Based on</th>
            <th className="bars" aria-hidden="true" />
            <th scope="col">Average miss</th>
            <th scope="col">Assuming no change</th>
            <th scope="col">{period === "week" ? "Weeks" : "Months"} tested</th>
          </tr>
        </thead>
        <tbody>
          {models.map((m) => (
            <tr key={m.model} className={m.current ? "current" : undefined}>
              <th scope="row">
                {NAMES[m.model] ?? m.model}
                {m.current && <span> (used here)</span>}
              </th>
              <td className="bars" aria-hidden="true">
                <div className="bar" style={{ width: width(m.error) }} />
                <div className="tick" style={{ left: width(m.naiveError) }} />
              </td>
              <td>{cents(m.error)}</td>
              <td>{cents(m.naiveError)}</td>
              <td>{m.forecasts}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">
        Bars show the average miss; the line marks the miss from assuming no change over the same
        dates. Models are ranked by how far they beat that line. {note}
      </p>
    </>
  );
}
