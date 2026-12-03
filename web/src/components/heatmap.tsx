import { formatDate } from "@/lib/format";
import type { Point } from "@/lib/types";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** Prices as a year-by-month grid, more colorful where eggs cost more. */
export function Heatmap({ points }: { points: Point[] }) {
  const byMonth = new Map<string, number[]>();
  for (const { date, value } of points) {
    const month = date.slice(0, 7);
    byMonth.set(month, [...(byMonth.get(month) ?? []), value]);
  }
  // Weekly prices are averaged over the month.
  const prices = new Map(
    [...byMonth].map(([month, v]) => [month, v.reduce((a, b) => a + b) / v.length]),
  );
  const values = [...prices.values()];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const years = [...new Set([...prices.keys()].map((m) => m.slice(0, 4)))].reverse();

  return (
    <table className="heatmap">
      <thead>
        <tr>
          <th scope="col">
            <span className="visually-hidden">Year</span>
          </th>
          {MONTHS.map((m) => (
            <th scope="col" key={m} aria-label={m}>
              {m[0]}
              <span className="wide">{m.slice(1)}</span>
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {years.map((year) => (
          <tr key={year}>
            <th scope="row">{year}</th>
            {MONTHS.map((m, i) => {
              const month = `${year}-${String(i + 1).padStart(2, "0")}`;
              const value = prices.get(month);
              if (value === undefined) return <td key={m} />;
              const share = `${Math.round(((value - min) / (max - min)) * 100)}%`;
              return (
                <td
                  key={m}
                  title={formatDate(month, "month")}
                  style={{
                    background: `color-mix(in oklab, var(--heat-high) ${share}, var(--heat-low))`,
                  }}
                >
                  {value.toFixed(2)}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
