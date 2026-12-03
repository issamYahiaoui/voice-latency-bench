import { expect, test } from "@playwright/test";

test("every page has the site header and is dark by default", async ({ page }) => {
  for (const path of ["/", "/playground", "/no-such-page"]) {
    await page.goto(path);
    const header = page.getByRole("banner");
    await expect(header.getByRole("link", { name: "voice-latency-bench" })).toBeVisible();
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

test("the theme button switches to light and the choice is remembered", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to light theme" }).press("Enter");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.goto("/playground");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
  await page.reload();
  await expect(page.locator("html")).not.toHaveAttribute("data-theme", "light");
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
