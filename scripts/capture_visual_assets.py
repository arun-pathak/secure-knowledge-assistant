#!/usr/bin/env python3
"""
Render Mermaid diagrams to PNG and capture UI / Swagger screenshots via Playwright.

Prerequisites:
  source .venv-demo/bin/activate   # or: pip install playwright && playwright install chromium

With a running API (docker compose up):
  python scripts/capture_visual_assets.py --base http://localhost:8000

Outputs under docs/screenshots/
"""

from __future__ import annotations

import argparse
import html
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIAGRAMS_DIR = ROOT / "docs" / "diagrams"
MERMAID_JS = Path(__file__).resolve().parent / "vendor" / "mermaid.min.js"
OUT_DIAGRAMS = ROOT / "docs" / "screenshots" / "diagrams"
OUT_APP = ROOT / "docs" / "screenshots" / "app"
STATIC_UI = ROOT / "app" / "static" / "index.html"


def _ensure_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise SystemExit(
            "Playwright not installed. Run: ./scripts/setup_demo_venv.sh"
        ) from e
    return sync_playwright


def _mermaid_html(source: str, mermaid_path: Path) -> str:
  diagram = html.escape(source.strip())
  return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <style>
    body {{ margin: 24px; background: #fff; font-family: system-ui, sans-serif; }}
    #out {{ display: inline-block; }}
  </style>
  <script>{mermaid_path.read_text(encoding="utf-8")}</script>
</head>
<body>
  <pre id="src" style="display:none">{diagram}</pre>
  <div id="out"></div>
  <script>
    mermaid.initialize({{ startOnLoad: false, theme: "neutral", securityLevel: "loose" }});
    const def = document.getElementById("src").textContent;
    const id = "g" + Date.now();
    mermaid.render(id, def).then(({{ svg }}) => {{
      document.getElementById("out").innerHTML = svg;
      document.body.dataset.ready = "1";
    }}).catch((e) => {{
      document.body.dataset.error = String(e);
    }});
  </script>
</body>
</html>"""


def _launch_browser(playwright):
    try:
        return playwright.chromium.launch(channel="chrome", headless=True)
    except Exception:
        return playwright.chromium.launch(headless=True)


def render_diagrams(sync_playwright, out_dir: Path) -> list[Path]:
    if not MERMAID_JS.is_file():
        raise SystemExit(
            f"Missing {MERMAID_JS}. Run: npm pack mermaid@10.9.3 in scripts/vendor "
            "and copy package/dist/mermaid.min.js to scripts/vendor/"
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    mmd_files = sorted(DIAGRAMS_DIR.glob("*.mmd"))
    if not mmd_files:
        print("No .mmd files in docs/diagrams")
        return []

    written: list[Path] = []
    with sync_playwright() as p:
        browser = _launch_browser(p)
        for mmd in mmd_files:
            png = out_dir / f"{mmd.stem}.png"
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            try:
                page.set_content(
                    _mermaid_html(mmd.read_text(encoding="utf-8"), MERMAID_JS)
                )
                page.wait_for_function(
                    "() => document.body.dataset.ready || document.body.dataset.error",
                    timeout=120_000,
                )
                err = page.evaluate("() => document.body.dataset.error || ''")
                if err:
                    print(f"  skip {mmd.name}: {err[:200]}")
                    continue
                el = page.locator("#out svg")
                el.wait_for(state="visible", timeout=30_000)
                box = el.bounding_box()
                if not box:
                    print(f"  skip {mmd.name}: no bounding box")
                    continue
                page.screenshot(
                    path=str(png),
                    clip={
                        "x": max(0, box["x"] - 16),
                        "y": max(0, box["y"] - 16),
                        "width": min(box["width"] + 32, 2000),
                        "height": min(box["height"] + 32, 2000),
                    },
                )
                written.append(png)
                print(f"  diagram {png.relative_to(ROOT)}")
            except Exception as e:
                print(f"  skip {mmd.name}: {e}")
            finally:
                page.close()
        browser.close()
    return written


def _wait_health(base: str, timeout: float = 20.0) -> bool:
    deadline = time.time() + timeout
    url = f"{base.rstrip('/')}/health"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                body = resp.read().decode()
            if '"ok"' in body:
                return True
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(2)
    return False


def capture_app(sync_playwright, base: str | None, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    with sync_playwright() as p:
        browser = _launch_browser(p)
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        if STATIC_UI.is_file():
            path = out_dir / "ui-static.png"
            page.goto(STATIC_UI.as_uri(), wait_until="networkidle")
            page.screenshot(path=str(path), full_page=True)
            written.append(path)
            print(f"  app {path.relative_to(ROOT)} (static; no API)")

        if not base:
            browser.close()
            return written

        if not _wait_health(base, timeout=20):
            print(f"  API not ready at {base}; skipping live UI/Swagger shots")
            browser.close()
            return written

        shots = [
            ("ui.png", f"{base.rstrip('/')}/ui", True),
            ("swagger-docs.png", f"{base.rstrip('/')}/docs", True),
            ("redoc.png", f"{base.rstrip('/')}/redoc", True),
            ("openapi-json.png", f"{base.rstrip('/')}/openapi.json", False),
        ]
        for name, url, full_page in shots:
            path = out_dir / name
            try:
                page.goto(url, wait_until="networkidle", timeout=60_000)
                if name == "ui.png":
                    page.select_option("#keyPreset", "general_key")
                    page.fill(
                        "#question", "How many PTO days do employees get?"
                    )
                elif name == "swagger-docs.png":
                    page.wait_for_selector(".swagger-ui", timeout=30_000)
                page.screenshot(path=str(path), full_page=full_page)
                written.append(path)
                print(f"  app {path.relative_to(ROOT)}")
            except Exception as e:
                print(f"  skip {name}: {e}")

        # POST /ask result via UI if controls exist
        ask_path = out_dir / "ui-ask-response.png"
        try:
            page.goto(f"{base.rstrip('/')}/ui", wait_until="networkidle", timeout=60_000)
            page.select_option("#keyPreset", "general_key")
            page.fill("#question", "How many PTO days do employees get?")
            page.click("#btnAsk")
            page.wait_for_selector("#resultCard:not([hidden])", timeout=90_000)
            page.wait_for_selector("#answer:not(:empty)", timeout=90_000)
            page.screenshot(path=str(ask_path), full_page=True)
            written.append(ask_path)
            print(f"  app {ask_path.relative_to(ROOT)}")
        except Exception as e:
            print(f"  skip ui-ask-response: {e}")

        browser.close()
    return written


def write_manifest(diagrams: list[Path], app_shots: list[Path]) -> None:
    manifest = ROOT / "docs" / "screenshots" / "manifest.json"
    prior: dict[str, list[str]] = {"diagrams": [], "app": []}
    if manifest.is_file():
        try:
            prior = json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    merged = {
        "diagrams": [str(p.relative_to(ROOT)) for p in diagrams]
        or prior.get("diagrams", []),
        "app": [str(p.relative_to(ROOT)) for p in app_shots]
        or prior.get("app", []),
    }
    manifest.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {manifest.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base",
        default="http://localhost:8000",
        help="API base URL for live captures (omit with --diagrams-only)",
    )
    parser.add_argument(
        "--diagrams-only",
        action="store_true",
        help="Only render Mermaid PNGs",
    )
    parser.add_argument(
        "--app-only",
        action="store_true",
        help="Only capture app screenshots",
    )
    args = parser.parse_args()

    sync_playwright = _ensure_playwright()
    diagrams: list[Path] = []
    app_shots: list[Path] = []

    if not args.app_only:
        print("Rendering diagrams…")
        diagrams = render_diagrams(sync_playwright, OUT_DIAGRAMS)

    if not args.diagrams_only:
        print("Capturing app screenshots…")
        base = None if args.diagrams_only else args.base
        app_shots = capture_app(sync_playwright, base, OUT_APP)

    write_manifest(diagrams, app_shots)
    return 0


if __name__ == "__main__":
    sys.exit(main())