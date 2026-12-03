"use client";

import { useSyncExternalStore } from "react";

/** Values match the data-theme selectors in themes.css. */
const COLOR_THEMES = {
  "charcoal-mustard": "Charcoal and mustard",
  "slate-ice": "Slate and ice",
  "matcha-cream": "Matcha and cream",
  "pine-apricot": "Pine and apricot",
  "aubergine-lime": "Aubergine and lime",
  "plum-blush": "Plum and blush",
  "cobalt-fog": "Cobalt and fog",
  "brick-linen": "Brick and linen",
};

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

function pick(theme: string) {
  if (theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  } else {
    delete document.documentElement.dataset.theme;
    localStorage.removeItem("theme");
  }
}

export function ThemePicker() {
  const theme = useSyncExternalStore(
    subscribe,
    () => document.documentElement.dataset.theme ?? "",
    () => "",
  );
  return (
    <select
      className="theme"
      aria-label="Theme"
      value={theme}
      onChange={(event) => pick(event.target.value)}
    >
      <option value="">Match system</option>
      <option value="light">Light</option>
      <option value="dark">Dark</option>
      <optgroup label="Color themes">
        {Object.entries(COLOR_THEMES).map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </optgroup>
    </select>
  );
}
