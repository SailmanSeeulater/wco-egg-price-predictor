"use client";

import { useActionState } from "react";
import { rerunBaseline } from "@/app/actions";

export function RerunButton() {
  const [message, action, pending] = useActionState(rerunBaseline, "");
  return (
    <form className="rerun" action={action}>
      <span role="status">{pending ? "This takes about 20 seconds." : message}</span>
      <button className="button" disabled={pending}>
        {pending ? "Running baseline…" : "Re-run baseline"}
      </button>
    </form>
  );
}
