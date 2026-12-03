/** Dates are "YYYY-MM-DD" strings throughout. */
export type Point = { date: string; value: number };
export type Forecast = Point & { low: number; high: number };
export type PastForecast = Point & { horizon: number; actual: number };
export type Accuracy = {
  horizon: number;
  model: string;
  /** Whether this is the model behind the published forecast. */
  current: boolean;
  forecasts: number;
  /** Average miss in dollars, for the model and for assuming no change. */
  error: number;
  naiveError: number;
};
