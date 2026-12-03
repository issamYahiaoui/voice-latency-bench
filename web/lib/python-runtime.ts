/**
 * Loads Pyodide and the vbench wheel from this site and calls `vbench.playground`.
 *
 * Everything is served from the site itself (`/pyodide/` and `/py/`, bundled by
 * `scripts/build_playground.py`); nothing is fetched from a third party, and nothing the
 * visitor enters leaves the browser.
 */
import type { PyodideInterface } from "pyodide";
import { z } from "zod";

import {
  SimulationSchema,
  timelineFromTimings,
  type Delays,
  type Timeline,
} from "@/lib/playground";

const ManifestSchema = z.strictObject({
  pyodide: z.string(),
  wheels: z.array(z.string().regex(/^[\w.+-]+\.whl$/)).min(1),
});

export interface PythonRuntime {
  pyodideVersion: string;
  vbenchVersion: string;
  simulate(
    delays: Delays,
  ): Promise<{ ok: true; timeline: Timeline } | { ok: false; error: string }>;
}

async function fetchOk(url: string): Promise<Response> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} returned HTTP ${response.status}`);
  return response;
}

export async function loadPythonRuntime(): Promise<PythonRuntime> {
  const manifest = ManifestSchema.parse(await (await fetchOk("/py/manifest.json")).json());
  // A runtime URL on this site, not a bundled module: Pyodide loads its own files beside it.
  const loaderUrl = "/pyodide/pyodide.mjs";
  const pyodideModule = (await import(
    /* webpackIgnore: true */ /* turbopackIgnore: true */ loaderUrl
  )) as { loadPyodide: (options: { indexURL: string }) => Promise<PyodideInterface> };
  const [pyodide, wheels] = await Promise.all([
    pyodideModule.loadPyodide({ indexURL: "/pyodide/" }),
    Promise.all(
      manifest.wheels.map(async (name) => {
        const data = await (await fetchOk(`/py/${name}`)).arrayBuffer();
        return new Uint8Array(data);
      }),
    ),
  ]);
  const sitePackages = String(pyodide.runPython("import site; site.getsitepackages()[0]"));
  for (const wheel of wheels) {
    pyodide.unpackArchive(wheel, "wheel", { extractDir: sitePackages });
  }
  pyodide.runPython("import importlib; importlib.invalidate_caches()");
  const playground = pyodide.pyimport("vbench.playground");
  const vbenchVersion = String(
    pyodide.runPython("from importlib.metadata import version; version('voice-latency-bench')"),
  );

  return {
    pyodideVersion: manifest.pyodide,
    vbenchVersion,
    async simulate(delays) {
      const raw: unknown = JSON.parse(await playground.simulate_turn_json(JSON.stringify(delays)));
      const result = SimulationSchema.parse(raw);
      return result.ok
        ? { ok: true, timeline: timelineFromTimings(result.timings) }
        : { ok: false, error: result.error };
    },
  };
}
