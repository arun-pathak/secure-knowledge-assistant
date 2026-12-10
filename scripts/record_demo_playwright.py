#!/usr/bin/env python3
"""
Record a <10 MB WebM demo of /ui answers vs test_questions_all.md using Playwright.

Prerequisites:
  pip install playwright
  python3 -m playwright install chromium
  API running at BASE_URL (default http://localhost:8000) with health status ok

Usage:
  python3 scripts/record_demo_playwright.py
  python3 scripts/record_demo_playwright.py --base http://localhost:8000 --out demo/sk_assistant_demo.webm
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS))

from demo_test_cases import DEMO_CASES  # noqa: E402

OVERLAY_CSS = """
#ska-demo-overlay {
  position: fixed; top: 12px; left: 12px; right: 12px; z-index: 99999;
  background: rgba(10, 16, 28, 0.92); color: #e8eef8; border: 1px solid #3d8bfd;
  border-radius: 10px; padding: 12px 14px; font: 14px/1.45 system-ui, sans-serif;
  box-shadow: 0 8px 32px rgba(0,0,0,0.45); pointer-events: none;
}
#ska-demo-overlay h4 { margin: 0 0 6px; font-size: 13px; color: #8b9cb3; text-transform: uppercase; letter-spacing: 0.06em; }
#ska-demo-overlay .row { margin: 4px 0; }
#ska-demo-overlay .label { color: #8b9cb3; }
"""


def _check_health(base: str) -> None:
    try:
        with urllib.request.urlopen(f"{base.rstrip('/')}/health", timeout=15) as resp:
            body = resp.read().decode()
    except urllib.error.URLError as e:
        raise SystemExit(
            f"API not reachable at {base}. Start stack: docker compose up -d api\n{e}"
        ) from e
    if '"ok"' not in body and '"starting"' in body:
        print("Warning: API still starting; waiting 30s...")
        time.sleep(30)
        with urllib.request.urlopen(f"{base.rstrip('/')}/health", timeout=60) as resp:
            body = resp.read().decode()
    if '"ok"' not in body:
        raise SystemExit(f"API not ready: {body[:200]}")


def _compress_video(src: Path, dst: Path, max_mb: float) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found; skipping compression (video may exceed 10 MB).")
        shutil.copy2(src, dst)
        return dst

    # Two-pass style single encode: vp9 CRF for small webm
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src),
        "-an",
        "-c:v",
        "libvpx-vp9",
        "-crf",
        "38",
        "-b:v",
        "0",
        "-row-mt",
        "1",
        "-vf",
        "scale=960:-2",
        str(dst),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    size_mb = dst.stat().st_size / (1024 * 1024)
    if size_mb > max_mb:
        cmd2 = [
            ffmpeg,
            "-y",
            "-i",
            str(dst),
            "-an",
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "45",
            "-b:v",
            "0",
            str(dst.with_suffix(".sm.webm")),
        ]
        subprocess.run(cmd2, check=True, capture_output=True)
        dst = dst.with_suffix(".sm.webm")
    return dst


def _inject_overlay(page, case, actual_answer: str, citations: str) -> None:
    payload = {
        "title": f"test_questions_all.md — Q{case.number} (Part {case.part}) · key: {case.api_key}",
        "question": case.question,
        "expected_answer": case.expected_answer,
        "expected_citation": case.expected_citation,
        "actual_answer": (actual_answer or "")[:500],
        "citations": (citations or "")[:400],
        "css": OVERLAY_CSS,
    }
    page.evaluate(
        """(data) => {
          let el = document.getElementById('ska-demo-overlay');
          if (!el) {
            const s = document.createElement('style');
            s.textContent = data.css;
            document.head.appendChild(s);
            el = document.createElement('div');
            el.id = 'ska-demo-overlay';
            document.body.appendChild(el);
          }
          const esc = (t) => t.replace(/</g, '&lt;');
          el.innerHTML = `
            <h4>${esc(data.title)}</h4>
            <div class="row"><span class="label">Question:</span> ${esc(data.question)}</div>
            <div class="row"><span class="label">Expected answer:</span> ${esc(data.expected_answer)}</div>
            <div class="row"><span class="label">Expected citation:</span> ${esc(data.expected_citation)}</div>
            <div class="row"><span class="label">Actual answer:</span> ${esc(data.actual_answer)}</div>
            <div class="row"><span class="label">Citations:</span> ${esc(data.citations)}</div>`;
        }""",
        payload,
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--out", default=str(ROOT / "demo" / "secure_knowledge_assistant_demo.webm"))
    parser.add_argument("--max-mb", type=float, default=10.0)
    parser.add_argument("--pause", type=float, default=4.0, help="Seconds to show each result")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_dir = out_path.parent / ".playwright_videos"
    raw_dir.mkdir(parents=True, exist_ok=True)

    _check_health(base)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise SystemExit(
            "Playwright Python package not found.\n\n"
            "Ubuntu 24.04 — use the project venv (recommended):\n"
            "  chmod +x scripts/setup_demo_venv.sh && ./scripts/setup_demo_venv.sh\n"
            "  source .venv-demo/bin/activate\n"
            "  python scripts/record_demo_playwright.py\n\n"
            "Or manually:\n"
            "  python3 -m venv .venv-demo && source .venv-demo/bin/activate\n"
            "  pip install playwright && python -m playwright install chromium\n"
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 960, "height": 540},
            record_video_dir=str(raw_dir),
            record_video_size={"width": 960, "height": 540},
            color_scheme="dark",
        )
        page = context.new_page()
        page.goto(f"{base}/ui", wait_until="networkidle", timeout=120_000)
        page.wait_for_timeout(1500)

        # Intro: README / architecture mention in overlay
        page.evaluate(
            """() => {
              const el = document.createElement('div');
              el.id = 'ska-demo-overlay';
              el.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#0f1419;color:#e7ecf3;display:flex;align-items:center;justify-content:center;padding:24px;text-align:center;font:18px/1.5 system-ui;';
              el.innerHTML = '<div><h2 style="margin:0 0 12px">Secure Knowledge Assistant</h2><p>Repo: README + Mermaid architecture diagram<br/>Scoring: test_questions_all.md</p></div>';
              document.body.appendChild(el);
            }"""
        )
        page.wait_for_timeout(2500)
        page.evaluate("() => document.getElementById('ska-demo-overlay')?.remove()")

        for case in DEMO_CASES:
            page.select_option("#keyPreset", case.api_key)
            page.wait_for_timeout(400)
            page.fill("#question", case.question)
            page.click("#btnAsk")
            page.wait_for_function(
                """() => {
                  const c = document.getElementById('resultCard');
                  const st = document.getElementById('status');
                  const busy = st && st.textContent && st.textContent.includes('Loading');
                  const shown = c && !c.hidden;
                  const err = st && st.classList.contains('error') && st.textContent;
                  return shown || err;
                }""",
                timeout=180_000,
            )
            page.wait_for_timeout(800)
            answer = page.locator("#answer").inner_text() if page.locator("#answer").count() else ""
            cites = page.locator(".citation").all_inner_texts()
            cite_str = "; ".join(cites) if cites else "(none)"
            _inject_overlay(page, case, answer or page.locator("#status").inner_text(), cite_str)
            page.wait_for_timeout(int(args.pause * 1000))

        # Sources tab quick check (Part F style)
        page.locator('button.tab[data-panel="sources"]').click()
        page.wait_for_timeout(500)
        page.select_option("#keyPreset", "general_key")
        page.click("#btnSources")
        page.wait_for_timeout(2000)
        page.locator('button.tab[data-panel="ask"]').click()
        page.wait_for_timeout(800)

        video = page.video
        page.close()
        context.close()
        browser.close()

        if video is None:
            raise SystemExit("No video recorded")
        raw_webm = Path(video.path())
        tmp = out_path.with_suffix(".raw.webm")
        shutil.copy2(raw_webm, tmp)
        final = _compress_video(tmp, out_path, args.max_mb)
        if final != out_path and final.exists():
            shutil.copy2(final, out_path)

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Saved: {out_path} ({size_mb:.2f} MB)")
    if size_mb > args.max_mb:
        print(
            f"Warning: still above {args.max_mb} MB — shorten --pause or install ffmpeg for vp9 compression."
        )


if __name__ == "__main__":
    main()