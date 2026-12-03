import { expect, test, type Page } from "@playwright/test";

async function firstAudio(page: Page, harness: string): Promise<number> {
  const text = await page
    .locator(`[data-harness="${harness}"] [data-testid="first-audio"]`)
    .textContent();
  return Number(text);
}

async function waitForPython(page: Page) {
  await expect(page.getByTestId("runtime-status")).toContainText("Python ready", {
    timeout: 45_000,
  });
}

test("opens with the benchmark delays and a visible result", async ({ page }) => {
  await page.goto("/playground");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("playground");
  // A result is visible before Python has loaded: the recorded benchmark run.
  await expect(page.locator('[data-harness="raw"]')).toBeVisible();
  await waitForPython(page);
  await expect(page.locator('[data-harness="raw"]')).toBeVisible();
  // With the benchmark delays the raw pipeline cannot deliver first audio before 700 ms.
  expect(await firstAudio(page, "raw")).toBeGreaterThanOrEqual(700);
  await expect(page.getByText(/computed live/)).toBeVisible();
});

test("an edited delay recomputes the turn in Python", async ({ page }) => {
  await page.goto("/playground");
  await waitForPython(page);
  const before = await firstAudio(page, "raw");
  await page.getByRole("spinbutton", { name: /^LLM first token/ }).fill("1300");
  await expect.poll(() => firstAudio(page, "raw")).toBeCloseTo(before + 1000, 0);
});

test("invalid input shows a readable error", async ({ page }) => {
  await page.goto("/playground");
  await waitForPython(page);
  await page.getByRole("spinbutton", { name: /^STT first partial/ }).fill("900");
  await expect(
    page.getByRole("region", { name: "Provider delays" }).getByRole("alert"),
  ).toContainText("STT first partial cannot arrive after STT final");
});

test("presets, language and playback work from the keyboard", async ({ page }) => {
  await page.goto("/playground");
  await waitForPython(page);
  const before = await firstAudio(page, "raw");
  await page.getByRole("radio", { name: "Slow LLM" }).focus();
  await page.keyboard.press("Enter");
  await expect.poll(() => firstAudio(page, "raw")).toBeGreaterThan(before + 800);
  await page.getByRole("radio", { name: "ar", exact: true }).click();
  await expect(page.locator('[data-harness="raw"]')).toBeVisible();
  await page.getByRole("button", { name: "Play the turn" }).press("Enter");
  await expect(page.getByText("Speaking.").first()).toBeVisible({ timeout: 15_000 });
});
