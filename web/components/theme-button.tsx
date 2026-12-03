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

/**
 * The theme switch: an icon and no text, a sun in the dark theme and a moon in the light one.
 * It is a toggle for "Light theme", pressed while the light theme is on, and the choice is
 * remembered in this browser.
 */
export function ThemeButton() {
  const theme = useSyncExternalStore<Theme>(subscribe, currentTheme, () => "dark");

  const toggle = () => {
    const next = nextTheme(theme);
    document.documentElement.dataset.theme = next;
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
      aria-label="Light theme"
      aria-pressed={theme === "light"}
      title="Light theme"
    />
  );
}
