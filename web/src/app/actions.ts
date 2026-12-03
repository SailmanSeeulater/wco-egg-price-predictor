"use server";

import { refresh } from "next/cache";

/** Asks the backend to backtest every model again, remake the forecast and load both. */
export async function rerunBaseline(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(`${process.env.BACKEND_URL}/run`, { method: "POST" });
  } catch (error) {
    console.error(error);
    return "The backend isn’t responding.";
  }
  if (response.ok) refresh();
  return response.text();
}
