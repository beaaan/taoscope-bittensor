"""Automated Playwright + FFmpeg demo video recorder for TaoScope (2026 Bittensor Global Hackathon)."""
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "demo"
FRAMES_DIR = DEMO_DIR / "frames"
OUTPUT_MP4 = DEMO_DIR / "taoscope-demo.mp4"


def inject_banner(page, step_label: str, subtitle: str) -> None:
    page.evaluate(
        """([step, sub]) => {
            let el = document.getElementById('demo-caption-bar');
            if (!el) {
                el = document.createElement('div');
                el.id = 'demo-caption-bar';
                Object.assign(el.style, {
                    position: 'fixed', left: '24px', right: '24px', bottom: '18px',
                    background: 'rgba(8, 11, 18, 0.94)', border: '1px solid #38bdf8',
                    borderRadius: '12px', padding: '12px 18px', zIndex: '99999',
                    fontFamily: 'Inter, Segoe UI, sans-serif', color: '#ebf0f8',
                    boxShadow: '0 10px 30px rgba(0,0,0,0.65)', display: 'flex',
                    alignItems: 'center', gap: '14px'
                });
                document.body.appendChild(el);
            }
            el.innerHTML = `<span style="background:#38bdf8;color:#03111c;font-weight:800;padding:4px 10px;border-radius:8px;font-size:12px;white-space:nowrap;">${step}</span><span style="font-size:14px;font-weight:500;">${sub}</span>`;
        }""",
        [step_label, subtitle],
    )


def main() -> None:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    for f in FRAMES_DIR.glob("*.png"):
        f.unlink()

    server = subprocess.Popen(
        [sys.executable, "-m", "taoscope", "serve", "--host", "127.0.0.1", "--port", "8421"],
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        time.sleep(2.5)
        scenes = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto("http://127.0.0.1:8421/", wait_until="networkidle")
            page.wait_for_timeout(1500)

            # Scene 1: Overview + Verified Finney Subnet Table
            inject_banner(
                page,
                "1 / 6 · TAOSCOPE FINNEY INTELLIGENCE",
                "Pure-Python atomic SubtensorModule storage decoder (state_queryStorageAt) across 17 Bittensor subnets at block #9.6M+.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_01.png"))
            scenes.append(("scene_01.png", 6))

            # Scene 2: Live Finney RPC Refresh
            page.click("#btn-live")
            page.wait_for_timeout(3500)
            inject_banner(
                page,
                "2 / 6 · LIVE FINNEY RPC REFRESH",
                "1-click live refresh directly from entrypoint-finney.opentensor.ai:443 — live Burn, TAO reserves, Alpha price & daily miner pools.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_02.png"))
            scenes.append(("scene_02.png", 6))

            # Scene 3: Forensic Filter (Serverless Upload + Zero Hidden Collateral)
            page.check("#flt-serverless")
            page.check("#flt-nocollat")
            page.click("#btn-filter")
            page.wait_for_timeout(800)
            inject_banner(
                page,
                "3 / 6 · FORENSIC TRAP FILTER",
                "Instantly filters out $2,076 hidden collateral traps (SN8) & Docker/24-7 GPU gates, surfacing low-burn serverless ML subnets.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_03.png"))
            scenes.append(("scene_03.png", 6))

            # Scene 4: Scroll down to Deterministic Simulators (AMM + Yuma + Eval)
            page.evaluate("window.scrollTo(0, 620)")
            page.select_option("#amm-preset", "22000,650000,15000")
            page.click("#btn-amm")
            page.wait_for_timeout(800)
            inject_banner(
                page,
                "4 / 6 · dTAO AMM HARVEST OPTIMIZER",
                "Exact constant-product k = TAO * AlphaIn simulation quantifies lump-sum slippage vs 7-chunk harvesting TAO savings.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_04.png"))
            scenes.append(("scene_04.png", 7))

            # Scene 5: Yuma Consensus v2 Collusion Clipping
            page.fill("#yuma-kappa", "0.55")
            page.fill("#yuma-alpha", "0.80")
            page.click("#btn-yuma")
            page.wait_for_timeout(800)
            inject_banner(
                page,
                "5 / 6 · YUMA CONSENSUS v2 SIMULATOR",
                "Verifies stake-weighted consensus clipping (kappa) neutralizing an outlier colluding validator + Liquid-Alpha Bond-EMA convergence.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_05.png"))
            scenes.append(("scene_05.png", 7))

            # Scene 6: Deterministic Multi-Subnet Miner Evaluation Harness
            page.select_option("#eval-arch", "kl_frontier")
            page.click("#btn-eval")
            page.wait_for_timeout(800)
            inject_banner(
                page,
                "6 / 6 · MULTI-SUBNET EVAL HARNESS",
                "Deterministic local evaluators for SN127 Model Soup, SN97 2-bit KL Frontier (with bpb cap), and SN67/120 Agent Pareto scoring.",
            )
            page.screenshot(path=str(FRAMES_DIR / "scene_06.png"))
            scenes.append(("scene_06.png", 7))

            browser.close()

        concat_path = FRAMES_DIR / "concat.txt"
        lines = []
        for fname, dur in scenes:
            lines.append(f"file '{fname}'")
            lines.append(f"duration {dur}")
        lines.append(f"file '{scenes[-1][0]}'")
        concat_path.write_text("\n".join(lines), encoding="utf-8")

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_path),
                "-vf",
                "fps=30,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "22",
                "-movflags",
                "+faststart",
                str(OUTPUT_MP4),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        print(f"WROTE DEMO VIDEO: {OUTPUT_MP4} ({OUTPUT_MP4.stat().st_size} bytes)")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()


if __name__ == "__main__":
    main()
