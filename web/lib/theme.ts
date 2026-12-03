export type Theme = "dark" | "light";

export const THEME_STORAGE_KEY = "theme";

export function nextTheme(current: Theme): Theme {
  return current === "light" ? "dark" : "light";
}

/**
 * Runs before first paint so a remembered light theme does not flash dark. Dark is the default
 * whatever the system preference.
 */
export const THEME_INIT_SCRIPT = `try{if(localStorage.getItem(${JSON.stringify(
  THEME_STORAGE_KEY,
)})==="light")document.documentElement.dataset.theme="light"}catch(e){}`;
