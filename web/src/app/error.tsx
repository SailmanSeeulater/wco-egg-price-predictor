"use client";

export default function Error({ retry }: { error: unknown; retry: () => void }) {
  return (
    <main>
      <h1>Prices didn’t load</h1>
      <p>The database may be stopped or still starting. Wait a moment, then try again.</p>
      <button className="button" onClick={() => retry()}>
        Try again
      </button>
    </main>
  );
}
