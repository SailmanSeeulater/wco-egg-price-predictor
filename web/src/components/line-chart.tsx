"use client";

import { useEffect, useRef, useState } from "react";
import { dayNumber, formatDate } from "@/lib/format";
import type { Product } from "@/lib/products";
import type { Forecast, Point } from "@/lib/types";

export type Line = { label: string; tone: "actual" | "forecast" | "cost"; points: Point[] };

type Props = {
  label: string;
  lines: Line[];
  /** Continues the first line into the future. */
  forecast?: Forecast[];
  format: (value: number) => string;
  period: Product["period"];
  height: number;
};

const MARGIN = { top: 12, bottom: 26, left: 50 };

/** Round tick values from zero to just past max. */
function valueTicks(max: number, count: number) {
  const rough = max / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= rough)!;
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, i) => i * step);
}

/** Evenly spaced month starts between two dates. */
function dateTicks(first: string, last: string, count: number) {
  const months = (date: string) => Number(date.slice(0, 4)) * 12 + Number(date.slice(5, 7)) - 1;
  const span = months(last) - months(first);
  const step = [1, 3, 6, 12, 24, 60, 120].find((s) => span / s <= count) ?? 240;
  const ticks = [];
  for (let m = Math.ceil(months(first) / step) * step; m <= months(last); m += step) {
    const date = new Date(Date.UTC(Math.floor(m / 12), m % 12)).toISOString().slice(0, 10);
    const text = step < 12 ? formatDate(date, "month", "short") : date.slice(0, 4);
    if (date >= first) ticks.push({ date, text });
  }
  return ticks;
}

export function LineChart({ label, lines, forecast = [], format, period, height }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [active, setActive] = useState<string | null>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const everyPoint = [...lines.flatMap((l) => l.points), ...forecast];
  const dates = [...new Set(everyPoint.map((p) => p.date))].sort();
  const first = dates[0];
  const last = dates.at(-1)!;
  const highest = Math.max(...everyPoint.map((p) => p.value), ...forecast.map((f) => f.high));
  const ticks = valueTicks(highest, height > 200 ? 5 : 3);

  const right = width - (forecast.length ? 48 : 12);
  const bottom = height - MARGIN.bottom;
  const perDay = (right - MARGIN.left) / (dayNumber(last) - dayNumber(first));
  const x = (date: string) => MARGIN.left + (dayNumber(date) - dayNumber(first)) * perDay;
  const y = (v: number) => bottom - (v / ticks.at(-1)!) * (bottom - MARGIN.top);
  const at = (date: string, value: number) => `${x(date).toFixed(1)},${y(value).toFixed(1)}`;

  // Lift the pen over dates with no published price.
  const path = (points: Point[]) =>
    points
      .map((p, i) => {
        const joined = i > 0 && dayNumber(p.date) - dayNumber(points[i - 1].date) <= 31;
        return `${joined ? "L" : "M"}${at(p.date, p.value)}`;
      })
      .join("");

  const latest = lines[0].points.at(-1)!;
  const end = forecast.at(-1);
  const rangePath =
    `M${at(latest.date, latest.value)}` +
    forecast.map((f) => `L${at(f.date, f.high)}`).join("") +
    forecast.toReversed().map((f) => `L${at(f.date, f.low)}`).join("") +
    "Z";

  const activeX = active === null ? 0 : x(active);
  const future = forecast.find((f) => f.date === active);
  const readings = lines.flatMap(({ label, tone, points }) => {
    const point = points.find((p) => p.date === active);
    return point ? [{ label, tone, value: point.value }] : [];
  });
  if (future) readings.push({ label: "Forecast", tone: "forecast", value: future.value });

  function onPointerMove(event: React.PointerEvent<SVGSVGElement>) {
    const pointer = event.clientX - event.currentTarget.getBoundingClientRect().left;
    const distance = (date: string) => Math.abs(x(date) - pointer);
    setActive(dates.reduce((best, d) => (distance(d) < distance(best) ? d : best)));
  }

  function onKeyDown(event: React.KeyboardEvent) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    const next = dates.indexOf(active ?? latest.date) + move;
    setActive(dates[Math.min(dates.length - 1, Math.max(0, next))]);
  }

  return (
    <div className="chart" ref={box}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${label}, ${formatDate(first, period)} to ${formatDate(last, period)}. Use the arrow keys to read values.`}
        tabIndex={0}
        onPointerMove={onPointerMove}
        onPointerLeave={() => setActive(null)}
        onFocus={() => setActive((current) => current ?? latest.date)}
        onBlur={() => setActive(null)}
        onKeyDown={onKeyDown}
      >
        {ticks.map((t) => (
          <g key={t}>
            <line className={t ? "grid" : "axis"} x1={MARGIN.left} x2={right} y1={y(t)} y2={y(t)} />
            <text x={MARGIN.left - 8} y={y(t)} dy="0.32em" textAnchor="end">
              {format(t)}
            </text>
          </g>
        ))}
        {dateTicks(first, last, (right - MARGIN.left) / 72).map(({ date, text }) => (
          <text key={date} x={x(date)} y={height - 6} textAnchor="middle">
            {text}
          </text>
        ))}

        {end && <path className="range" d={rangePath} />}
        {lines.map((l) => (
          <path key={l.label} className={`line ${l.tone}`} d={path(l.points)} />
        ))}
        {end && (
          <>
            <path className="line forecast" d={path([latest, ...forecast])} />
            <text className="end-label" x={right + 8} y={y(end.value)} dy="0.32em">
              {format(end.value)}
            </text>
          </>
        )}

        {readings.length > 0 && (
          <line className="crosshair" x1={activeX} x2={activeX} y1={MARGIN.top} y2={bottom} />
        )}
        {readings.map((r) => (
          <circle key={r.label} className={`dot ${r.tone}`} cx={activeX} cy={y(r.value)} r={5} />
        ))}
      </svg>
      {readings.length > 0 && (
        <div
          className="tooltip"
          role="status"
          style={activeX > width / 2 ? { right: width - activeX + 12 } : { left: activeX + 12 }}
        >
          <span>{formatDate(active!, period)}</span>
          {readings.map((r) => (
            <span key={r.label} className={`key ${r.tone}`}>
              <strong>{format(r.value)}</strong> {r.label}
            </span>
          ))}
          {future && (
            <span>
              Likely {format(future.low)} – {format(future.high)}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
