import { expect, type Page, test } from "@playwright/test";

/** Every harness is run in every language, so a per-language table has this many rows each. */
const HARNESSES = 3;

/** The languages in the bundled results, read from the page's own language filter. */
async function benchmarkedLanguages(page: Page): Promise<string[]> {
  const options = page.locator(".filter-bar").getByRole("radio");
  await expect(options.first()).toHaveText("all");
  const labels = await options.allTextContents();
  const languages = labels.map((l) => l.trim()).filter((l) => l !== "all");
  expect(languages).toEqual(expect.arrayContaining(["en", "ar"]));
  return languages;
}

test("every page has the site header and is dark by default", async ({ page }) => {
  for (const path of ["/", "/playground", "/no-such-page"]) {
    await page.goto(path);
    const header = page.getByRole("banner");
    await expect(header.getByRole("link", { name: "Stopwatch" })).toBeVisible();
    await expect(header.getByRole("link", { name: "GitHub" })).toHaveAttribute(
      "href",
      /github\.com\/issamYahiaoui\/voice-latency-bench/,
    );
    await expect(header.getByRole("link", { name: "All projects" })).toBeVisible();
    await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
  }
});

test("dark is the default even when the system prefers light", async ({ browser }) => {
  const context = await browser.newContext({ colorScheme: "light" });
  const page = await context.newPage();
  await page.goto("/");
  const background = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(background).toBe("rgb(10, 10, 10)");
  await context.close();
});

test("the theme switch is an icon, switches to light and is remembered", async ({ page }) => {
  await page.goto("/");
  const toggle = page.getByRole("banner").getByRole("button", { name: "Light theme" });
  await expect(toggle).toHaveText("");
  await expect(toggle).toHaveAttribute("aria-pressed", "false");
  await toggle.press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(toggle).toHaveAttribute("aria-pressed", "true");
  await page.goto("/playground");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("banner").getByRole("button", { name: "Light theme" }).click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
  await page.reload();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
});

test("the header reads brand, All projects, GitHub, then the theme switch", async ({ page }) => {
  await page.goto("/");
  const order = await page
    .getByRole("banner")
    .locator("a, button")
    .evaluateAll((nodes) =>
      nodes.map((n) => n.textContent?.trim() || n.getAttribute("aria-label")),
    );
  expect(order).toEqual(["Stopwatch", "All projects", "GitHub", "Light theme"]);
});

test("results use the shared blocks: data tables, a JSON tree and code", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("figure.block table.data").first()).toBeVisible();
  await expect(page.locator("pre:not(.block pre)")).toHaveCount(0);
  const tree = page.locator("figure.block .tree");
  await expect(tree).toContainText("commit");
  await expect(page.locator("figure.block code[data-lang=sh]")).toContainText("make bench");
  // Sorting by a header reorders the rows and marks the column.
  const latency = page.getByRole("region", { name: "Latency per stage" });
  const harness = latency.getByRole("columnheader", { name: "Harness" });
  await harness.getByRole("button").click();
  await expect(harness).toHaveAttribute("aria-sort", "ascending");
  const first = await latency.locator("tbody tr td:first-child").first().textContent();
  expect(first).toBe("livekit");
});

test("fonts are served by the site itself", async ({ page }) => {
  const fontHosts = new Set<string>();
  page.on("request", (r) => {
    if (r.resourceType() === "font") fontHosts.add(new URL(r.url()).host);
  });
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  const own = new URL(page.url()).host;
  expect([...fontHosts]).toEqual([own]);
  const loaded = await page.evaluate(() =>
    [...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family),
  );
  expect(loaded).toEqual(expect.arrayContaining(["Outfit", "DM Sans"]));
});

test("the missing page offers a way back", async ({ page }) => {
  await page.goto("/no-such-page");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("does not exist");
  await page.getByRole("link", { name: "Results" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("the barge-in section shows the time to stop for every harness", async ({ page }) => {
  await page.goto("/");
  const languages = await benchmarkedLanguages(page);
  const section = page.getByRole("region", { name: "Stopping on a barge-in" });
  await expect(section).toContainText("ms after its first audio");
  const rows = section.locator("figure.block table.data tbody tr");
  await expect(rows).toHaveCount(HARNESSES * languages.length);
  await expect(rows.first().locator("td.num").first()).toHaveText(/^\d+\.\d$/);
});

test("the CPU and memory section shows every harness", async ({ page }) => {
  await page.goto("/");
  const languages = await benchmarkedLanguages(page);
  const section = page.getByRole("region", { name: "CPU and memory" });
  await expect(section).toContainText("getrusage");
  const rows = section.locator("figure.block table.data tbody tr");
  await expect(rows).toHaveCount(HARNESSES * languages.length);
  await expect(rows.first().locator("td.num")).toHaveCount(4);
  await expect(rows.first().locator("td.num").first()).toHaveText(/^\d+\.\d$/);
  await page.getByRole("radio", { name: "ar", exact: true }).click();
  await expect(rows).toHaveCount(HARNESSES);
});

test("the history shows time to first audio per harness over releases", async ({ page }) => {
  await page.goto("/");
  const languages = await benchmarkedLanguages(page);
  const section = page.getByRole("region", { name: "Over releases" });
  const charts = section.getByRole("img", { name: /p50 time to first audio in/ });
  await expect(charts).toHaveCount(languages.length);
  await expect(charts.first()).toHaveAccessibleName(/over \d+ releases.*raw:.*pipecat:/);
  const rows = section.locator("figure.block table.data tbody tr");
  const all = await rows.count();
  expect(all).toBeGreaterThan(HARNESSES * languages.length);
  // The language filter applies to the history too.
  await page.getByRole("radio", { name: "ar", exact: true }).click();
  await expect(charts).toHaveCount(1);
  await expect(charts.first()).toHaveAccessibleName(/in ar over/);
  await expect.poll(() => rows.count()).toBeLessThan(all);
  const shown = await rows.locator("td:nth-child(4)").allTextContents();
  expect(shown.length).toBeGreaterThan(0);
  expect(new Set(shown)).toEqual(new Set(["ar"]));
});
