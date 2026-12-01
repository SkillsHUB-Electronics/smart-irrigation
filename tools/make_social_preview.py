"""Build docs/brand/social-preview.png (1280 x 640) from the logo and the dashboard screenshot.

    python tools/make_social_preview.py        needs Edge or Chrome
"""
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "brand" / "social-preview.png"

HTML = """<!doctype html><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; }}
body {{ width: 1280px; height: 640px; overflow: hidden; position: relative; font-family: "Segoe UI", Arial, sans-serif;
       color: #101828; background: linear-gradient(120deg, #ffffff 0%, #eaf7ee 55%, #cfeccf 100%); }}
.text {{ position: absolute; left: 60px; top: 56px; width: 500px; }}
.mark {{ width: 78px; height: 82px; }}
h1 {{ font-size: 66px; font-style: italic; line-height: 1.04; margin-top: 18px; }}
p {{ font-size: 26px; line-height: 1.35; margin-top: 18px; color: #344054; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 28px; }}
.chips span {{ padding: 7px 16px; border-radius: 22px; background: #0b7a2c; color: #fff; font-size: 19px; font-weight: 600; }}
.by {{ position: absolute; left: 60px; bottom: 58px; font-size: 21px; font-weight: 600; color: #065a1f; z-index: 2; }}
.shot {{ position: absolute; left: 596px; top: 142px; width: 640px; border-radius: 18px; border: 8px solid #101828;
        box-shadow: 0 24px 60px #0b3d1a55; }}
svg.hills {{ position: absolute; left: 0; bottom: 0; }}
</style>
<svg class="hills" width="1280" height="46" viewBox="0 0 1280 46"><path d="M0 46V18C190-10 380 12 580 30 800 48 1060 0 1280 8v38z" fill="#8fd46a"/>
<path d="M0 46V34c250-20 470 14 700 6s390-30 580-14v20z" fill="#2f9e35"/></svg>
<div class="text">
  <svg class="mark" viewBox="0 0 42 44"><path d="M28 2s-13 17-13 27a13 13 0 0 0 26 0C41 19 28 2 28 2z" fill="none" stroke="#0e8f5a" stroke-width="3"/>
    <path d="M2 18c14-2 22 8 20 24C8 42 0 32 2 18z" fill="#3cb54a"/><path d="M5 22c8 5 12 10 15 18" stroke="#fff" stroke-width="1.5" fill="none"/></svg>
  <h1>Smart<br>Irrigation</h1>
  <p>Solar-powered watering and plant monitoring for tomato, with a touch dashboard.</p>
  <div class="chips"><span>Raspberry Pi 5</span><span>Python</span><span>Solar power</span></div>
</div>
<div class="by">SkillsHUB Electronics</div>
<img class="shot" src="{shot}" alt="">
"""


def main():
    browsers = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    browser = next(b for b in browsers if Path(b).exists())
    shot = (ROOT / "docs" / "images" / "screen_dashboard.png").as_uri()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page = Path(folder) / "card.html"
        page.write_text(HTML.format(shot=shot), encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={folder}/p",
                        "--window-size=1280,640", "--virtual-time-budget=3000", f"--screenshot={OUT}", page.as_uri()],
                       capture_output=True, timeout=90)
    print("saved", OUT, f"{OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
