#!/usr/bin/env python3
"""Слайды 2–4 креативов Авито: выгоды, причины и симптомы, диагностика.

Первый слайд собирает build/avito.py — он «обложка» объявления.
Здесь — три содержательных слайда той же серии: цветовая схема и иконка
те же, что у обложки, но макет другой, чтобы карусель читалась как
последовательность, а не как четыре одинаковые картинки.

Запуск:  python3 build/avito_extra.py
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from avito import ADS, DISCLAIMER, FONTS, H, OUT, SCRATCH, W, fonts_css, logo_svg  # noqa: E402
from avito_content import CONTENT  # noqa: E402
from avito_icons import ICONS  # noqa: E402
from avito_short import short  # noqa: E402
from avito import SCHEMES  # noqa: E402

CHECK = ('<svg viewBox="0 0 24 24" class="tick"><path d="m5 13 4.5 4.5L19 7"/></svg>')


def base_css(s: dict) -> str:
    """Общая часть стилей для всех трёх слайдов."""
    return f"""
:root{{
  --white:#FFFFFF; --small-details:#C4E4DD; --soft-acent:#A3D5CD; --acent:#31706E;
  --decorative:#F0E6D2; --warm-acent:#D2A679; --dark-grey:#3C3C3C;
  --mint-wash:#F4FAF8; --acent-deep:#1B3F3E;
  --fd:'ODA Display','Jost',sans-serif; --ft:'ODA Text','Golos Text',sans-serif;
}}
*{{box-sizing:border-box; margin:0; padding:0}}
html,body{{width:{W}px; height:{H}px}}
body{{background:{s['bg']}; color:{s['ink']}; font-family:var(--ft);
  position:relative; overflow:hidden; -webkit-font-smoothing:antialiased}}
.glow{{position:absolute; width:1100px; height:1100px; border-radius:50%;
  background:radial-gradient(circle,{s['ico']}2b,transparent 66%);
  right:-340px; top:-400px; pointer-events:none}}
.pad{{position:absolute; inset:0; padding:88px 104px; display:flex; flex-direction:column}}
.head{{display:flex; align-items:flex-start; justify-content:space-between; gap:40px}}
.logo{{display:flex; flex-direction:column; gap:8px; line-height:1}}
.logo__w{{font-family:var(--fd); font-weight:400; font-size:78px; letter-spacing:.04em}}
.logo__d{{font-size:22px; line-height:1.3; opacity:.72}}
.badge{{
  display:inline-flex; align-items:center; gap:16px; flex:none;
  border:2px solid {s['chipBd']}; background:{s['chip']}; color:{s['chipInk']};
  border-radius:999px; padding:22px 38px; font-size:34px; font-weight:600;
}}
.badge .mini{{width:52px; height:52px; flex:none}}
.badge .mini *{{fill:none; stroke:{s['chipInk']}; stroke-width:3.4;
  stroke-linecap:round; stroke-linejoin:round}}
h2{{font-family:var(--fd); font-weight:500; font-size:96px; line-height:1.02;
  letter-spacing:-.02em}}
h2 em{{font-style:normal; color:{s['acc']}}}
.tick{{width:46px; height:46px; flex:none; fill:none; stroke:{s['acc']};
  stroke-width:2.6; stroke-linecap:round; stroke-linejoin:round}}
.mid{{margin:auto 0}}
.foot{{display:flex; align-items:flex-end;
  justify-content:space-between; gap:40px; padding-top:44px}}
.fine{{font-size:30px; line-height:1.35; color:{s['fine']}; max-width:36ch}}
.city{{font-family:var(--fd); font-size:40px; font-weight:500; color:{s['acc']}}}
"""


def head_block(ad: dict, s: dict) -> str:
    return f"""<div class="head">
  {logo_svg(s['logo'])}
  <span class="badge"><svg class="mini" viewBox="0 0 100 100">{ICONS[ad['icon']]}</svg>
    {ad['t'].replace('<br>', ' ')}</span>
</div>"""


def foot_block(s: dict) -> str:
    return f"""<div class="foot">
  <p class="fine">{DISCLAIMER}</p>
  <p class="city">Краснодар</p>
</div>"""


def page(ad: dict, s: dict, extra_css: str, body: str) -> str:
    return (f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
{fonts_css()}
{base_css(s)}
{extra_css}
</style></head><body>
<div class="glow"></div>
<div class="pad">
  {head_block(ad, s)}
  <div class="mid">{body}</div>
  {foot_block(s)}
</div></body></html>""")


# ── Слайд 2: выгоды и аргументы ──────────────────────────────────────
def slide_benefits(ad: dict) -> str:
    s = SCHEMES[ad["scheme"]]
    c = CONTENT[ad["n"]]
    cards = "".join(
        f"""<div class="b">{CHECK}<p class="b__t">{short(t)}</p></div>"""
        for t, _ in c["benefits"])
    css = f"""
.grid{{display:grid; grid-template-columns:1fr 1fr; gap:44px 56px; margin-top:64px}}
.b{{display:flex; gap:28px; align-items:flex-start}}
.b__t{{font-family:var(--fd); font-size:70px; font-weight:500; line-height:1.08;
  color:{s['ink']}; letter-spacing:-.01em}}
"""
    return page(ad, s, css, f"""<h2>Что это <em>даёт</em></h2>
<div class="grid">{cards}</div>""")


# ── Слайд 3: причины и симптомы ──────────────────────────────────────
def slide_causes(ad: dict) -> str:
    s = SCHEMES[ad["scheme"]]
    c = CONTENT[ad["n"]]
    col = lambda title, items: (
        f"""<div class="col"><p class="col__t">{title}</p><ul>"""
        + "".join(f"<li>{short(i)}</li>" for i in items[:3]) + "</ul></div>")
    css = f"""
.cols{{display:grid; grid-template-columns:1fr 1fr; gap:64px; margin-top:60px}}
.col__t{{font-family:var(--fd); font-size:52px; font-weight:500; color:{s['acc']};
  margin-bottom:34px; padding-bottom:22px; border-bottom:3px solid {s['chipBd']}}}
.col ul{{list-style:none; display:grid; gap:30px}}
.col li{{position:relative; padding-left:46px; font-size:52px; line-height:1.2;
  color:{s['ink']}; font-family:var(--fd); font-weight:400}}
.col li::before{{content:""; position:absolute; left:0; top:.44em; width:16px; height:16px;
  border-radius:50%; background:{s['acc']}; opacity:.6}}
"""
    return page(ad, s, css, f"""<h2>Почему возникает <em>и как проявляется</em></h2>
<div class="cols">{col('Причины', c['causes'])}{col('Симптомы', c['symptoms'])}</div>""")


# ── Слайд 4: диагностика и результат приёма ──────────────────────────
def slide_diag(ad: dict) -> str:
    s = SCHEMES[ad["scheme"]]
    c = CONTENT[ad["n"]]
    steps = "".join(
        f"""<div class="st"><span class="st__n">{i}</span>
        <p class="st__t">{t}</p><p class="st__d">{short(d)}</p></div>"""
        for i, (t, d) in enumerate(c["diag"], 1))
    outs = "".join(f"<li>{CHECK}<span>{short(o)}</span></li>" for o in c["outcome"][:2])
    css = f"""
.steps{{display:grid; grid-template-columns:repeat(3,1fr); gap:40px; margin-top:56px}}
.st{{border-top:4px solid {s['chipBd']}; padding-top:30px}}
.st__n{{font-family:var(--fd); font-size:44px; font-weight:500; color:{s['acc']};
  display:block; margin-bottom:18px; font-variant-numeric:tabular-nums}}
.st__t{{font-family:var(--fd); font-size:56px; font-weight:500; line-height:1.06;
  margin-bottom:16px}}
.st__d{{font-size:38px; line-height:1.24; color:{s['sub']}}}
.out{{margin-top:64px}}
.out__t{{font-family:var(--fd); font-size:46px; font-weight:500; color:{s['acc']};
  margin-bottom:28px}}
.out ul{{list-style:none; display:grid; gap:24px}}
.out li{{display:flex; gap:26px; align-items:flex-start; font-size:50px;
  line-height:1.18; color:{s['ink']}; font-family:var(--fd); font-weight:400}}
"""
    return page(ad, s, css, f"""<h2>Как проходит <em>первичный приём</em></h2>
<div class="steps">{steps}</div>
<div class="out"><p class="out__t">Что вы получите</p><ul>{outs}</ul></div>""")


SLIDES = [("benefits", slide_benefits), ("causes", slide_causes), ("diag", slide_diag)]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    tmp = SCRATCH / "avito_tmp"
    tmp.mkdir(exist_ok=True)

    jobs = []
    for ad in ADS:
        if ad["n"] not in CONTENT:
            sys.exit(f"нет контента для объявления {ad['n']}")
        for idx, (name, fn) in enumerate(SLIDES, start=2):
            f = tmp / f"{ad['n']:02d}-{idx}.html"
            f.write_text(fn(ad), encoding="utf-8")
            jobs.append({"html": str(f),
                         "out": str(OUT / f"avito-{ad['n']:02d}-{idx}-{name}.jpg")})

    import json
    (tmp / "jobs2.json").write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    shot = tmp / "shot2.py"
    shot.write_text(f'''
import json
from playwright.sync_api import sync_playwright
jobs = json.load(open({str(tmp / "jobs2.json")!r}, encoding="utf-8"))
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
        args=["--no-sandbox", "--force-color-profile=srgb", "--font-render-hinting=none"])
    pg = b.new_page(viewport={{"width": {W}, "height": {H}}}, device_scale_factor=1)
    for i, j in enumerate(jobs, 1):
        pg.goto("file://" + j["html"], wait_until="load")
        pg.wait_for_timeout(300)
        pg.screenshot(path=j["out"], type="jpeg", quality=92)
        if i % 10 == 0:
            print(f"  {{i}}/{{len(jobs)}}")
    b.close()
''', encoding="utf-8")
    subprocess.run([sys.executable, str(shot)], check=True)

    files = sorted(OUT.glob("*.jpg"))
    total = sum(f.stat().st_size for f in files)
    print(f"\nвсего в папке: {len(files)} файлов, {total/1024/1024:.1f} МБ")


if __name__ == "__main__":
    main()
