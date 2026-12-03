"""Bundle what the browser playground needs into web/public, so the site serves it itself.

- Pyodide's runtime files, copied from the `pyodide` package in web/node_modules.
- The `vbench` wheel, built from this checkout with `uv build`.
- The wheels `vbench.playground` imports at runtime, at the versions pinned in uv.lock,
  downloaded from the URL recorded there and checked against its SHA-256.

Run `pnpm install` in web/ first. Usage: python3 scripts/build_playground.py
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
PYODIDE_SRC = WEB / "node_modules" / "pyodide"
PYODIDE_OUT = WEB / "public" / "pyodide"
WHEELS_OUT = WEB / "public" / "py"
PYODIDE_FILES = (
    "pyodide.mjs",
    "pyodide.asm.mjs",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
)
# Runtime imports of vbench.playground beyond the standard library (raw.py writes spans).
RUNTIME_WHEELS = ("opentelemetry-api", "typing-extensions")


def copy_pyodide() -> str:
    if not PYODIDE_SRC.is_dir():
        sys.exit(f"{PYODIDE_SRC} is missing: run `pnpm install` in web/ first")
    shutil.rmtree(PYODIDE_OUT, ignore_errors=True)
    PYODIDE_OUT.mkdir(parents=True)
    for name in PYODIDE_FILES:
        shutil.copy2(PYODIDE_SRC / name, PYODIDE_OUT / name)
    package = json.loads((PYODIDE_SRC / "package.json").read_text())
    return str(package["version"])


def build_vbench_wheel() -> str:
    before = set(WHEELS_OUT.glob("voice_latency_bench-*.whl"))
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(WHEELS_OUT), "--quiet"], cwd=ROOT, check=True
    )
    built = sorted(set(WHEELS_OUT.glob("voice_latency_bench-*.whl")) - before) or sorted(before)
    return built[-1].name


def locked_wheel(name: str) -> tuple[str, str]:
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    for package in lock["package"]:
        if package["name"] == name:
            wheel = package["wheels"][0]
            return wheel["url"], wheel["hash"].removeprefix("sha256:")
    sys.exit(f"{name} is not in uv.lock")


def fetch_wheel(name: str) -> str:
    url, sha256 = locked_wheel(name)
    filename = url.rsplit("/", 1)[-1]
    with urllib.request.urlopen(url, timeout=60) as response:
        data: bytes = response.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"{filename}: SHA-256 does not match uv.lock")
    (WHEELS_OUT / filename).write_bytes(data)
    return filename


def main() -> None:
    shutil.rmtree(WHEELS_OUT, ignore_errors=True)
    WHEELS_OUT.mkdir(parents=True)
    manifest = {
        "pyodide": copy_pyodide(),
        "wheels": [build_vbench_wheel(), *(fetch_wheel(n) for n in RUNTIME_WHEELS)],
    }
    (WHEELS_OUT / ".gitignore").unlink(missing_ok=True)  # written by uv build
    (WHEELS_OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"playground bundle: Pyodide {manifest['pyodide']}, wheels {manifest['wheels']}")


if __name__ == "__main__":
    main()
