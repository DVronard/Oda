#!/usr/bin/env python3
"""Стенд: имитация страницы Tilda с вставленными блоками ODA.

Блоки проверялись поодиночке — этого мало. На Tilda они попадают на одну
страницу, рядом со штатными блоками, внутрь обёрток .t-rec/.t123, а их
стили и скрипты делят страницу со стилями и скриптами Tilda.

Стенд собирает такую страницу и проверяет:
  - ошибки в консоли;
  - горизонтальную прокрутку;
  - не переопределил ли блок типографику штатных блоков Tilda;
  - работает ли липкая шапка за пределами своего блока;
  - дубли id на странице.

Запуск:  python3 build/tilda_sim.py
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOCKS = ROOT / "blocks"
SCRATCH = pathlib.Path("/tmp/claude-0/-home-user-Oda/"
                       "fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad")

# Приближение штатных стилей Tilda: то, что реально стоит в t-*.css
TILDA_CSS = """
body{margin:0;font-family:Arial,sans-serif;font-size:16px;line-height:1.55;color:#000;background:#fff}
.t-rec{position:relative}
.t123{padding:0}
.t-container{max-width:1200px;margin:0 auto;padding:0 20px}
.t-title{font-size:36px;line-height:1.23;font-weight:600;margin:0 0 20px;color:#000}
.t-text{font-size:18px;line-height:1.55;color:#000;margin:0 0 16px}
.t-text a,.t-descr a{color:#ff8562;text-decoration:underline}
.t-btn{display:inline-block;padding:14px 30px;background:#ff8562;color:#fff;
  border-radius:4px;text-decoration:none;font-size:16px}
.t-img{max-width:100%}
.tilda-header{position:fixed;top:0;left:0;right:0;z-index:990;height:64px;
  background:#222;color:#fff;display:flex;align-items:center;padding:0 24px;font-size:15px}
.tilda-cookie{position:fixed;left:16px;bottom:16px;z-index:9000;background:#fff;
  border:1px solid #ddd;border-radius:8px;padding:12px 16px;font-size:14px;box-shadow:0 6px 24px rgba(0,0,0,.12)}
.t-popup{position:fixed;inset:0;z-index:9000;display:none}
"""

STOCK_ABOVE = """
<div class="t-rec" id="rec100000001">
  <div class="t-container">
    <h2 class="t-title">Штатный блок Tilda сверху</h2>
    <p class="t-text">Обычный текст Tilda с <a href="#">ссылкой Tilda</a> внутри.
    Он должен остаться таким, каким его задают настройки сайта.</p>
    <a class="t-btn" href="#">Кнопка Tilda</a>
  </div>
</div>
"""

STOCK_BELOW = STOCK_ABOVE.replace("сверху", "снизу").replace("100000001", "100000002")


def build_page(files) -> str:
    recs = []
    for i, f in enumerate(files, start=1):
        code = f.read_text(encoding="utf-8")
        recs.append(f'<div class="t-rec" id="rec2000000{i:02d}">'
                    f'<div class="t123">{code}</div></div>')
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Стенд Tilda</title><style>{TILDA_CSS}</style></head>
<body class="t-body">
<div class="tilda-header">Штатная шапка Tilda (fixed, z-index 990)</div>
{STOCK_ABOVE}
{"".join(recs)}
{STOCK_BELOW}
<div class="tilda-cookie">Мы используем куки</div>
</body></html>"""


CHECK_JS = r"""
() => {
  const out = {};
  out.docWidth = document.documentElement.scrollWidth;
  out.viewport = window.innerWidth;
  out.hScroll = document.documentElement.scrollWidth - window.innerWidth;

  // дубли id
  const ids = {};
  document.querySelectorAll('[id]').forEach(e => {
    ids[e.id] = (ids[e.id] || 0) + 1;
  });
  out.dupIds = Object.entries(ids).filter(([, n]) => n > 1).map(([k, n]) => k + '×' + n);

  // не поехала ли типографика штатных блоков
  const probe = (sel, props) => {
    const e = document.querySelector(sel);
    if (!e) return null;
    const cs = getComputedStyle(e);
    const o = {};
    props.forEach(p => o[p] = cs[p]);
    return o;
  };
  out.tildaTitle = probe('#rec100000001 .t-title', ['fontFamily', 'color', 'marginBottom', 'fontSize']);
  out.tildaText  = probe('#rec100000001 .t-text',  ['fontFamily', 'color', 'marginBottom', 'fontSize']);
  out.tildaLink  = probe('#rec100000001 .t-text a', ['color']);
  out.tildaBtn   = probe('#rec100000001 .t-btn',   ['backgroundColor', 'color']);
  out.body       = probe('body', ['fontFamily', 'fontSize', 'lineHeight', 'backgroundColor', 'color']);
  out.htmlOverflowX = getComputedStyle(document.documentElement).overflowX;
  out.htmlScrollBehavior = getComputedStyle(document.documentElement).scrollBehavior;

  // штатная картинка Tilda: не сделали ли её display:block принудительно
  const im = document.createElement('img');
  im.className = 't-img'; im.alt = '';
  im.src = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';
  document.querySelector('#rec100000001 .t-container').appendChild(im);
  out.tildaImgDisplay = getComputedStyle(im).display;
  im.remove();

  return out;
}
"""


def main() -> None:
    files = sorted(BLOCKS.glob("[0-9][0-9]-*.html"))
    if not files:
        sys.exit("нет блоков в blocks/")

    SCRATCH.mkdir(parents=True, exist_ok=True)
    page = SCRATCH / "tilda_sim.html"
    page.write_text(build_page(files), encoding="utf-8")
    print(f"стенд: {page}  ({page.stat().st_size/1024:.0f} КБ, {len(files)} блоков)")

    runner = SCRATCH / "tilda_sim_run.py"
    runner.write_text(f'''
import json
from playwright.sync_api import sync_playwright

CHECK = """{CHECK_JS}"""

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
        args=["--no-sandbox"])
    res = {{}}
    for w, h, key in ((1440, 900, "desktop"), (390, 844, "mobile")):
        pg = b.new_page(viewport={{"width": w, "height": h}})
        errs = []
        pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.goto("file://" + {str(page)!r}, wait_until="load")
        pg.wait_for_timeout(1200)
        data = pg.evaluate(CHECK)
        data["consoleErrors"] = errs

        # липкая шапка: остаётся ли она на экране после прокрутки
        hdr = pg.query_selector("#oda-b01 .hdr")
        if hdr:
            before = hdr.bounding_box()
            pg.evaluate("window.scrollTo(0, 2500)")
            pg.wait_for_timeout(400)
            after = hdr.bounding_box()
            data["stickyHeader"] = {{
                "beforeY": before["y"] if before else None,
                "afterY": after["y"] if after else None,
                "staysOnScreen": bool(after and 0 <= after["y"] <= 120),
            }}
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(300)

        pg.screenshot(path={str(SCRATCH)!r} + "/tilda-sim-" + key + ".jpg",
                      type="jpeg", quality=70, full_page=False)
        res[key] = data
        pg.close()
    b.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))
''', encoding="utf-8")
    r = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:]); print(r.stderr[-3000:]); sys.exit(1)
    print(r.stdout)

    import json
    data = json.loads(r.stdout[r.stdout.index("{"):])
    fails = []
    for view, d in data.items():
        def bad(cond, what):
            if cond:
                fails.append(f"{view}: {what}")
        bad(d["consoleErrors"], f"ошибки в консоли — {d['consoleErrors']}")
        bad(d["hScroll"] > 0, f"горизонтальная прокрутка {d['hScroll']} px")
        bad(d["dupIds"], f"дубли id — {d['dupIds']}")
        bad("Arial" not in d["tildaTitle"]["fontFamily"],
            "блок переопределил шрифт заголовков Тильды")
        bad("Arial" not in d["body"]["fontFamily"], "блок переопределил шрифт страницы")
        bad(d["tildaLink"]["color"] != "rgb(255, 133, 98)", "блок перекрасил ссылки Тильды")
        bad(d["tildaImgDisplay"] != "inline", "блок изменил display картинок Тильды")
        bad(d["htmlOverflowX"] != "visible", "блок трогает overflow страницы")
        bad(d["htmlScrollBehavior"] != "auto", "блок трогает прокрутку страницы")
        bad(not d.get("stickyHeader", {}).get("staysOnScreen"),
            "шапка не держится наверху")

    if fails:
        print("\nПРОВЕРКА НЕ ПРОЙДЕНА:")
        for f in fails:
            print("  ✗", f)
        sys.exit(1)
    print("проверка пройдена: блоки не задевают страницу Тильды")


if __name__ == "__main__":
    main()
