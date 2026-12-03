import { describe, expect, it } from "vitest";

import { THEME_INIT_SCRIPT, THEME_STORAGE_KEY, nextTheme } from "@/lib/theme";

type FakeStorage = { getItem: (key: string) => string | null };

function runInitScript(stored: string | null, storageThrows = false) {
  const root = { dataset: {} as Record<string, string> };
  const localStorage: FakeStorage = {
    getItem: (key) => {
      if (storageThrows) throw new Error("blocked");
      return key === THEME_STORAGE_KEY ? stored : null;
    },
  };
  // The script is plain JavaScript inlined in <head>; run it against a stand-in document.
  new Function("localStorage", "document", THEME_INIT_SCRIPT)(localStorage, {
    documentElement: root,
  });
  return root.dataset.theme;
}

describe("theme", () => {
  it("toggles between dark and light", () => {
    expect(nextTheme("dark")).toBe("light");
    expect(nextTheme("light")).toBe("dark");
  });

  it("stays dark by default, whatever is not a stored light choice", () => {
    expect(runInitScript(null)).toBeUndefined();
    expect(runInitScript("dark")).toBeUndefined();
    expect(runInitScript("purple")).toBeUndefined();
  });

  it("applies a remembered light choice before paint", () => {
    expect(runInitScript("light")).toBe("light");
  });

  it("ignores blocked storage", () => {
    expect(runInitScript("light", true)).toBeUndefined();
  });
});
