#!/usr/bin/env python3
"""Собирает PDF-инструкцию по переносу блоков в Tilda.

Обложка печатается без полей (фон в край), остальные страницы — с полями
и номерами внизу. Поэтому рендерится в два прохода и склеивается: задать
разные поля для первой и последующих страниц одним проходом нельзя.

Запуск:  python3 build/manual.py
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import brandfonts  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "build" / "manual.tpl.html"
OUT = ROOT / "Инструкция-Tilda-ODA.pdf"
SCRATCH = pathlib.Path(
    "/tmp/claude-0/-home-user-Oda/fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad"
)
FONTS = SCRATCH / "fonts"
CHROME = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"

FOOTER = """
<div style="width:100%; font-size:7pt; color:#999999; padding:0 16mm;
     font-family:-apple-system,'Segoe UI',sans-serif; display:flex;
     justify-content:space-between; align-items:center;">
  <span>ODA · Инструкция по переносу блоков в Tilda</span>
  <span class="pageNumber"></span>
</div>
"""
EMPTY = '<div style="display:none"></div>'


def build_html() -> pathlib.Path:
    faces = brandfonts.faces_css(brandfonts.fetch(FONTS), as_roles=False)
    if not faces:
        print("  ! фирменные шрифты не скачались, документ выйдет на запасных")
    html = TPL.read_text(encoding="utf-8").replace("__FONTS__", faces)
    tmp = SCRATCH / "manual.html"
    tmp.write_text(html, encoding="utf-8")
    return tmp


def render(src: pathlib.Path) -> None:
    runner = SCRATCH / "manual_render.py"
    runner.write_text(f'''
from playwright.sync_api import sync_playwright

SRC = {str(src)!r}
FOOTER = {FOOTER!r}
EMPTY = {EMPTY!r}
OUTDIR = {str(SCRATCH)!r}

with sync_playwright() as p:
    b = p.chromium.launch(executable_path={CHROME!r}, args=["--no-sandbox"])
    pg = b.new_page()
    pg.goto("file://" + SRC, wait_until="load")
    pg.wait_for_timeout(1200)
    pg.evaluate("document.fonts.ready")

    # обложка: без полей, фон уходит в край листа
    pg.add_style_tag(content=".sec{{display:none !important}}")
    pg.pdf(path=OUTDIR + "/manual-cover.pdf", format="A4", print_background=True,
           margin={{"top": "0", "bottom": "0", "left": "0", "right": "0"}})

    # остальное: поля и номера страниц
    pg.add_style_tag(content=".cover{{display:none !important}} .sec{{display:block !important}}"
                     " .sec:first-of-type{{page-break-before:auto !important}}")
    pg.pdf(path=OUTDIR + "/manual-body.pdf", format="A4", print_background=True,
           display_header_footer=True, header_template=EMPTY, footer_template=FOOTER,
           margin={{"top": "16mm", "bottom": "18mm", "left": "16mm", "right": "16mm"}})
    b.close()
print("страницы отрендерены")
''', encoding="utf-8")
    r = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(1)
    print(r.stdout.strip())


def merge() -> None:
    from pypdf import PdfWriter
    w = PdfWriter()
    for part in ("manual-cover.pdf", "manual-body.pdf"):
        w.append(str(SCRATCH / part))
    with open(OUT, "wb") as f:
        w.write(f)


def main() -> None:
    src = build_html()
    render(src)
    merge()
    from pypdf import PdfReader
    n = len(PdfReader(str(OUT)).pages)
    print(f"{OUT}  —  {OUT.stat().st_size/1024:.0f} КБ, {n} страниц")


if __name__ == "__main__":
    main()
