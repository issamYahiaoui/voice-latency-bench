// Walkthrough video generator: records the results page with on-screen captions, then
// converts to MP4 with ffmpeg. Run with `make walkthrough` after `cd web && pnpm build`.
// Output: docs/walkthrough.mp4 (1 to 3 minutes).
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, readFileSync, renameSync } from "node:fs";
import { tmpdir } from "node:os";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";

// createRequire honours NODE_PATH, so a globally installed Playwright works too.
const { chromium } = createRequire(import.meta.url)("playwright");

const root = resolve(import.meta.dirname, "..");
const site = join(root, "web", "out");
const report = readFileSync(join(root, "results", "latest.md"), "utf8");
const port = 4791;

const scenes = [
  { caption: "Stopwatch measures how much latency a voice agent framework adds.", ms: 6000 },
  { caption: "The same STT, LLM and TTS run through three harnesses: raw calls, Pipecat and LiveKit Agents.", ms: 7000 },
  { caption: "Providers are fakes with fixed delays: 200 ms STT, 300 ms LLM first token, 150 ms TTS first byte.", ms: 8000, terminal: true },
  { caption: "Every timestamp is taken with a monotonic clock at the port boundary, from the end of user speech.", ms: 8000, terminal: true },
  { caption: "vbench run writes versioned JSON; vbench report renders the Markdown table.", ms: 7000, terminal: true },
  { caption: "The results page reads the same JSON. Sort by any stage.", ms: 8000, action: "sort" },
  { caption: "Per-stage bars split time to first audio into STT, LLM, TTS and the harness's own share.", ms: 9000, action: "bars" },
  { caption: "Overhead is each harness's time to first audio minus the raw baseline, at p50 and p95.", ms: 9000, action: "overhead" },
  { caption: "Filter by language: English and Arabic run the same pipeline.", ms: 8000, action: "arabic" },
  { caption: "With real providers (bench/openai.yaml), the same run adds word error rate per language.", ms: 8000 },
  { caption: "Reproduce: uv sync --all-extras, then make bench.", ms: 7000 },
];

function serve() {
  const server = spawn("python3", ["-m", "http.server", String(port), "--directory", site], {
    stdio: "ignore",
  });
  return server;
}

async function caption(page, text) {
  await page.evaluate((t) => {
    let el = document.getElementById("wt-caption");
    if (!el) {
      el = document.createElement("div");
      el.id = "wt-caption";
      Object.assign(el.style, {
        position: "fixed", left: "50%", bottom: "28px", transform: "translateX(-50%)",
        maxWidth: "1100px", padding: "14px 22px", borderRadius: "10px", zIndex: "9999",
        background: "rgba(10,10,10,0.9)", color: "#ffffff", font: "500 22px/1.35 \"DM Sans\", system-ui, sans-serif",
        textAlign: "center",
      });
      document.body.appendChild(el);
    }
    el.textContent = t;
  }, text);
}

async function terminal(page, show) {
  await page.evaluate(
    ({ show, report }) => {
      let el = document.getElementById("wt-terminal");
      if (!show) return el?.remove();
      if (el) return;
      el = document.createElement("pre");
      el.id = "wt-terminal";
      el.textContent = "$ uv run vbench run --config bench/overhead.yaml\n\n" + report;
      Object.assign(el.style, {
        position: "fixed", inset: "24px 24px 120px 24px", margin: 0, padding: "20px",
        background: "#0a0a0a", color: "#f5f5f5", font: "13px/1.45 \"JetBrains Mono\", ui-monospace, monospace",
        overflow: "hidden", borderRadius: "10px", zIndex: "9998", whiteSpace: "pre",
      });
      document.body.appendChild(el);
    },
    { show, report },
  );
}

async function act(page, action) {
  const scrollTo = async (heading) => {
    await page.evaluate((h) => {
      const el = [...document.querySelectorAll("h1, h2, h3, [data-slot=card-title]")].find(
        (e) => e.textContent?.trim() === h,
      );
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, heading);
  };
  if (action === "sort") {
    const header = page.getByRole("button", { name: /first audio/i }).first();
    if (await header.count()) await header.click();
  } else if (action === "bars") {
    await scrollTo("Where the time goes");
  } else if (action === "overhead") {
    await scrollTo("Harness overhead");
  } else if (action === "arabic") {
    await page.evaluate(() => window.scrollTo(0, 0));
    const ar = page.getByRole("radio", { name: "ar", exact: true }).first();
    if (await ar.count()) await ar.click();
  }
}

const server = serve();
const videoDir = mkdtempSync(join(tmpdir(), "walkthrough-"));
try {
  await new Promise((r) => setTimeout(r, 1000));
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    recordVideo: { dir: videoDir, size: { width: 1280, height: 720 } },
  });
  const page = await context.newPage();
  await page.goto(`http://127.0.0.1:${port}/`);
  for (const scene of scenes) {
    await terminal(page, Boolean(scene.terminal));
    if (scene.action) await act(page, scene.action);
    await caption(page, scene.caption);
    await page.waitForTimeout(scene.ms);
  }
  await context.close();
  await browser.close();
} finally {
  server.kill();
}
const [webm] = readdirSync(videoDir).filter((f) => f.endsWith(".webm"));
const tmpMp4 = join(videoDir, "walkthrough.mp4");
execFileSync("ffmpeg", [
  "-y", "-loglevel", "error", "-i", join(videoDir, webm),
  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "28", "-movflags", "+faststart", tmpMp4,
]);
renameSync(tmpMp4, join(root, "docs", "walkthrough.mp4"));
console.log("wrote docs/walkthrough.mp4");
