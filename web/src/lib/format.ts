import type { Product } from "./products";

type Period = Product["period"];

/** Days since 1970, for placing dates on a chart. */
export const dayNumber = (date: string) => Date.parse(date) / 86_400_000;

/** "January 2027", or "December 7, 2026" for weekly prices. */
export function formatDate(date: string, period: Period, style: "long" | "short" = "long") {
  return new Date(date).toLocaleDateString("en-US", {
    month: style,
    year: "numeric",
    day: period === "week" ? "numeric" : undefined,
    timeZone: "UTC",
  });
}

export const dollars = (value: number) => `$${value.toFixed(2)}`;
export const whole = (value: number) => Math.round(value).toLocaleString("en-US");
export const decimal = (value: number) => value.toFixed(1);
export const cents = (value: number) =>
  `${(value * 100).toFixed(value < 0.1 ? 1 : 0)}¢`;
export const count = (n: number, noun: string) => `${n} ${noun}${n === 1 ? "" : "s"}`;
