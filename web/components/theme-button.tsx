"use client";

import { useSyncExternalStore } from "react";

import { THEME_STORAGE_KEY, nextTheme, type Theme } from "@/lib/theme";

function subscribe(onChange: () => void): () => void {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

function currentTheme(): Theme {
  return document.documentElement.dataset.theme === "light" ? "light" : "dark";
}

/** Switches between the dark default and light, and remembers the choice in this browser. */
export function ThemeButton() {
  const theme = useSyncExternalStore<Theme>(subscribe, currentTheme, () => "dark");

  const toggle = () => {
    const next = nextTheme(theme);
    if (next === "light") document.documentElement.dataset.theme = "light";
    else delete document.documentElement.dataset.theme;
    try {
      localStorage.setItem(THEME_STORAGE_KEY, next);
    } catch {
      // Storage can be blocked; the switch still works for this page view.
    }
  };

  return (
    <button
      type="button"
      className="theme"
      onClick={toggle}
      aria-label={theme === "light" ? "Switch to dark theme" : "Switch to light theme"}
    >
      {theme === "light" ? "Dark" : "Light"}
    </button>
  );
}
