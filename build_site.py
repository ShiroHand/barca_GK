"""Build the GitHub Pages site in _site/ from the dashboard's page files and data.

The dashboard files (dashboard/*.html, *.css, *.js) are the same ones the Claude viewer shows;
site/ adds an HTML shell, theme variables and a small stand-in for the viewer's data layer.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "data").mkdir(parents=True)
    body = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
    body = re.sub(r'<meta name="dash-[^"]*"[^>]*>\n?', "", body)
    body = re.sub(r'<link rel="stylesheet" href="gk-style.css">\n?', "", body)
    shell = (ROOT / "site" / "shell.html").read_text(encoding="utf-8")
    (OUT / "index.html").write_text(shell.replace("<!--BODY-->", body), encoding="utf-8")
    for name in ["gk-style.css", "gk-core.js", "gk-draw.js"]:
        shutil.copy(ROOT / "dashboard" / name, OUT / name)
    for name in ["site-base.css", "dash-shim.js", "d3.min.js", "d3-LICENSE.txt"]:
        shutil.copy(ROOT / "site" / name, OUT / name)
    for f in (ROOT / "dashboard" / "data").iterdir():
        shutil.copy(f, OUT / "data" / f.name)
    (OUT / ".nojekyll").write_text("")
    print("built", OUT)


if __name__ == "__main__":
    main()
