"""Makes static/<cv.pdf> from content/*.yml. Needs Google Chrome or Chromium.

    python tools/make_cv.py [path to the browser]
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


cv = read("content/cv.yml")
page = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True).get_template("cv-pdf.html").render(
    site=read("site.yml"), home=read("content/home.yml"), cv=cv,
    data=read("content/data.yml"), publications=read("content/publications.yml"))
browser = sys.argv[1] if len(sys.argv) > 1 else next(
    filter(None, map(shutil.which, ("google-chrome", "chromium", "chrome", "msedge"))), None)
if not browser:
    sys.exit("No browser found: give its path as the first argument.")
out = ROOT / "static" / cv["pdf"]
with tempfile.TemporaryDirectory() as tmp:
    html = Path(tmp, "cv.html")
    html.write_text(page, encoding="utf-8")
    subprocess.run([browser, "--headless", "--no-sandbox", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                    f"--print-to-pdf={out}", html.as_uri()], check=True, capture_output=True)
print(out, out.stat().st_size // 1024, "KB")
