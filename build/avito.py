#!/usr/bin/env python3
"""Генерирует 20 креативов для объявлений Авито по брендбуку ODA.

Каждый макет рендерится в браузере и снимается в JPG 1920×1440 (4:3) —
это рекомендованный Авито формат. Тексты взяты из медиаплана.

Запуск:  python3 build/avito.py
"""
import base64
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "avito"
SCRATCH = pathlib.Path(
    "/tmp/claude-0/-home-user-Oda/fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad"
)
FONTS = SCRATCH / "fonts"

W, H = 1920, 1440

FACES = [("ODA Display", "Jost", 300), ("ODA Display", "Jost", 400),
         ("ODA Display", "Jost", 500), ("ODA Text", "GolosText", 400),
         ("ODA Text", "GolosText", 500), ("ODA Text", "GolosText", 600)]
RANGES = {
    "cyrillic": "U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116",
    "latin": ("U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, "
              "U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, "
              "U+2212, U+2215, U+FEFF, U+FFFD"),
}

import avito_photos
import brandfonts
from avito_icons import ICONS

SCHEMES = {
    "teal":  dict(bg="var(--acent)", ink="#fff", sub="rgba(255,255,255,.82)",
                  acc="var(--decorative)", chip="rgba(255,255,255,.14)",
                  chipInk="#fff", chipBd="rgba(255,255,255,.26)", ico="var(--soft-acent)",
                  logo="#fff", fine="rgba(255,255,255,.74)"),
    "deep":  dict(bg="var(--acent-deep)", ink="#fff", sub="rgba(255,255,255,.78)",
                  acc="var(--warm-acent)", chip="rgba(255,255,255,.12)",
                  chipInk="#fff", chipBd="rgba(255,255,255,.22)", ico="var(--soft-acent)",
                  logo="#fff", fine="rgba(255,255,255,.72)"),
    "mint":  dict(bg="var(--small-details)", ink="var(--acent-deep)", sub="rgba(27,63,62,.76)",
                  acc="var(--acent)", chip="#fff", chipInk="var(--acent)",
                  chipBd="rgba(49,112,110,.2)", ico="var(--acent)",
                  logo="var(--acent)", fine="rgba(27,63,62,.72)"),
    "cream": dict(bg="var(--decorative)", ink="var(--acent-deep)", sub="rgba(27,63,62,.74)",
                  acc="var(--acent)", chip="#fff", chipInk="var(--acent)",
                  chipBd="rgba(49,112,110,.18)", ico="var(--acent)",
                  logo="var(--acent)", fine="rgba(27,63,62,.72)"),
    # acc здесь бирюзовый, а не золотой: Warm Acent на почти белом фоне даёт
    # контраст 1.9:1 — для аудитории 50+ это нечитаемо. Разнообразие держится
    # на фонах, а не на цвете мелкого текста.
    "light": dict(bg="var(--mint-wash)", ink="var(--acent)", sub="rgba(60,60,60,.8)",
                  acc="var(--acent)", chip="#fff", chipInk="var(--acent)",
                  chipBd="rgba(49,112,110,.18)", ico="var(--acent)",
                  logo="var(--acent)", fine="rgba(60,60,60,.72)"),
}

# ── 20 креативов: короткий заголовок, боль одной строкой, плашка ─────
ADS = [
    dict(n=1,  cat="Ортопедия", t="Лечение<br>коленного сустава", accent="без операции",
         pain="Ноет ночью, больно ходить по лестнице",
         chip="Приём и УЗИ — 0 ₽", icon="knee", scheme="teal", photo="knee-uzi",
         t_short="Лечение колена"),
    dict(n=2,  cat="Ортопедия", t="Лечение<br>тазобедренного сустава", accent="без операции",
         pain="Боль в паху, трудно надеть носок",
         chip="Приём и УЗИ — 0 ₽", icon="hip", scheme="mint", photo="hip-consult",
         t_short="Лечение бедра"),
    dict(n=3,  cat="Регенеративная медицина", t="SVF-терапия", accent="стволовые клетки",
         pain="Хондропротекторы уже не помогают",
         chip="Одна процедура · эффект 2–5 лет", icon="cell", scheme="deep"),
    dict(n=4,  cat="Регенеративная медицина", t="PRP-терапия", accent="плазмотерапия",
         pain="Ноет к вечеру, спорт пришлось бросить",
         chip="Более 2 750 пациентов прошли курс", icon="drop", scheme="light",
         photo="prp-blood"),
    dict(n=5,  cat="Регенеративная медицина", t="Коллагеновая<br>ОТК-терапия", accent="суставы и связки",
         pain="Сустав разболтан и подворачивается",
         chip="Приём и УЗИ — 0 ₽", icon="collagen", scheme="cream"),
    dict(n=6,  cat="Второе мнение", t="Альтернатива<br>замене сустава", accent="укол вместо протеза",
         pain="Вам назвали дату операции",
         chip="Второе мнение и УЗИ — 0 ₽", icon="implant", scheme="teal", photo="joint-model",
         t_short="Второе мнение"),
    dict(n=7,  cat="Позвоночник", t="Лечение грыжи<br>позвоночника", accent="без операции",
         pain="Прострелило так, что не разогнуться",
         chip="Приём и УЗИ — 0 ₽", icon="spine", scheme="mint"),
    dict(n=8,  cat="Позвоночник", t="Лечение<br>протрузии дисков", accent="боль в пояснице",
         pain="Спина ноет к вечеру и после работы",
         chip="Приём и УЗИ — 0 ₽", icon="disc", scheme="light"),
    dict(n=9,  cat="Неврология", t="Защемление нерва", accent="корешковый синдром",
         pain="Простреливает в ногу, немеют пальцы",
         chip="Снимаем острую боль", icon="nerve", scheme="deep", photo="nerve-consult"),
    dict(n=10, cat="Неврология", t="Боль в шее<br>и головная боль", accent="приём невролога",
         pain="Голова болит несколько раз в неделю",
         chip="Приём невролога — 0 ₽", icon="head", scheme="cream"),
    dict(n=11, cat="Ортопедия", t="Лечение<br>плечевого сустава", accent="периартрит, тендинит",
         pain="Не поднять руку выше плеча",
         chip="Приём и УЗИ — 0 ₽", icon="shoulder", scheme="teal", photo="shoulder-injection",
         t_short="Лечение плеча"),
    dict(n=12, cat="Ортопедия", t="Лечение мениска", accent="без операции",
         pain="Колено заклинивает и подворачивается",
         chip="Приём и УЗИ — 0 ₽", icon="meniscus", scheme="light", photo="meniscus-uzi"),
    dict(n=13, cat="Ортопедия", t="Киста Бейкера", accent="без операции и пункции",
         pain="Под коленом распирает, мешает согнуть",
         chip="УЗИ в день обращения", icon="knee_cyst", scheme="mint"),
    dict(n=14, cat="Ортопедия", t="Локоть теннисиста", accent="эпикондилит",
         pain="Больно пожать руку и повернуть ключ",
         chip="Приём и УЗИ — 0 ₽", icon="elbow", scheme="cream"),
    dict(n=15, cat="Ортопедия", t="Пяточная шпора", accent="плантарный фасциит",
         pain="Первый шаг утром — как на гвоздь",
         chip="Приём и УЗИ — 0 ₽", icon="heel", scheme="deep", photo="heel-pain"),
    dict(n=16, cat="Ортопедия", t="Лечение бурсита", accent="без операции",
         pain="Сустав распух и стал горячим",
         chip="УЗИ в день обращения", icon="bursa", scheme="teal", photo="physio"),
    dict(n=17, cat="Купирование боли", t="Блокада сустава<br>и позвоночника", accent="снять острую боль",
         pain="Боль такая, что не разогнуться",
         chip="Под контролем УЗИ", icon="syringe", scheme="light", photo="blockade-kit",
         t_short="Блокада боли"),
    dict(n=18, cat="Диагностика", t="УЗИ суставов", accent="расшифровка в день приёма",
         pain="Болит, а что с ним — непонятно",
         chip="Заключение сразу на приёме", icon="ultrasound", scheme="mint", photo="diagnostics"),
    dict(n=19, cat="Приём", t="Травматолог-ортопед", accent="приём и УЗИ — 0 ₽",
         pain="Болит месяцами, а ответа нет",
         chip="Стаж врачей 8–20 лет", icon="stethoscope", scheme="cream", photo="ortho-uzi"),
    dict(n=20, cat="Приём", t="Приём невролога", accent="лечение боли в спине",
         pain="Болит регулярно, а вы привыкли",
         chip="Приём невролога — 0 ₽", icon="neuro", scheme="deep", photo="consult-clipboard"),
]

DISCLAIMER = "Имеются противопоказания. Необходима консультация специалиста"

# Адрес и телефон на картинки намеренно не выносим: Авито считает контактные
# данные на фото поводом для снятия объявления. Город оставляем — это гео, не контакт.


def b64(p: pathlib.Path) -> str:
    return base64.b64encode(p.read_bytes()).decode("ascii")


def fonts_css() -> str:
    """Шрифты для рендера креативов.

    Сначала фирменные Involve и AAStetica: они лежат в проекте Tilda клиента
    и качаются в кэш сборки. Их всего четыре начертания — Involve 500/600
    и AAStetica 400/500, — поэтому синтетический жир отключён: без этого
    браузер дорисовал бы недостающий вес сам и буквы поплыли бы.

    Если сети нет — работают прежние стендины Jost и Golos Text.
    """
    brand = brandfonts.fetch(FONTS)
    if brand:
        return ("*{font-synthesis-weight:none}\n"
                + brandfonts.faces_css(brand, as_roles=True))
    print("  ! фирменные шрифты не скачались, рендерю стендинами")
    out = []
    for fam, stem, w in FACES:
        for subset, urange in RANGES.items():
            f = FONTS / f"{stem}-{w}-{subset}.woff2"
            if not f.exists():
                sys.exit(f"нет шрифта: {f}")
            out.append("@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
                       "src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s}"
                       % (fam, w, b64(f), urange))
    return "\n".join(out)


def logo_svg(color: str) -> str:
    """Логотип ODA рисуем текстом — векторный файл цветной и на тёмном не читается."""
    return (
        '<div class="logo" style="color:%s">'
        '<span class="logo__w">ODA</span>'
        '<span class="logo__d">Сеть медицинских центров<br>ортопедии и неврологии</span>'
        '</div>' % color
    )


def build_html(ad: dict, fonts: str) -> str:
    s = SCHEMES[ad["scheme"]]
    icon = ICONS[ad["icon"]]

    # Целевой снимок в правой колонке. Иконка при этом не исчезает,
    # а уходит наверх фоновым знаком: без неё правая половина
    # разваливается на «картинку и пустоту».
    chip_html = (
        '<span class="chip">'
        '<svg width="32" height="32" viewBox="0 0 24 24"><path d="m5 13 4.5 4.5L19 7"'
        f' fill="none" stroke="{s["chipInk"]}" stroke-width="2.4"'
        ' stroke-linecap="round" stroke-linejoin="round"/></svg>'
        f'{ad["chip"]}</span>')

    shot, shot_css, chip_top = "", "", ""
    head = ad["t"]
    photo = avito_photos.data_uri(SCRATCH, ad["photo"], width=1920) if ad.get("photo") else None
    if photo:
        pspec = avito_photos.PHOTOS[ad["photo"]]
        pos = pspec.get("pos", "50% 50%")
        shot = (f'<figure class="shot"><img src="{photo}" '
                f'alt="{pspec["alt"]}"></figure>')
        # Снимок во всю ширину и на две трети высоты. Карточка сбоку была
        # 880×520; в ленте Авито картинка ужимается примерно в пять раз,
        # и от неё оставалось 176×104 — разглядеть колено уже нельзя.
        # Полоса 1920×860 больше по площади в три с половиной раза.
        #
        # Текст ужат до сути: без строки про боль, заголовок в одну строку.
        # Иначе для снимка не осталось бы места, а мелкий текст поверх
        # фотографии для аудитории 50+ хуже, чем его отсутствие.
        # Плашка переезжает в верхний ряд к логотипу: в колонке под
        # заголовком она съедала высоту, которая нужна снимку.
        chip_top = chip_html
        head = ad.get("t_short") or ad["t"]
        shot_css = f"""
.pad{{padding:78px 104px 0}}
.mid .chip{{display:none}}
.mid{{margin:0 0 auto; max-width:1600px; padding-top:30px}}
.cat{{font-size:30px}}
h1{{font-size:132px; max-width:none; margin-top:22px; line-height:.98}}
.acc{{font-size:92px; margin-top:4px}}
.pain{{display:none}}
.chip{{margin-top:0; font-size:50px; padding:28px 54px}}
.top{{display:flex; align-items:center; justify-content:space-between; gap:48px}}
.shot{{position:absolute; left:0; right:0; bottom:0; height:860px; overflow:hidden}}
.shot img{{width:100%; height:100%; object-fit:cover;
  object-position:{pos}; display:block}}
/* Затемнение снизу: под ним лежит обязательное предупреждение, а там
   светлая простыня и нога — без подложки белый текст на них пропадает. */
.shot::after{{content:""; position:absolute; left:0; right:0; bottom:0; height:360px;
  background:linear-gradient(to bottom,transparent 0%,rgba(10,28,27,.45) 40%,
    rgba(10,28,27,.90) 78%,rgba(10,28,27,.97) 100%)}}
.foot{{position:relative; padding-bottom:56px}}
.fine{{color:#FFFFFF; max-width:38ch}}
/* Город уже стоит в надзаголовке — второй раз он только загромождает кадр. */
.city{{display:none}}
.ico{{display:none}}
"""
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>
{fonts}
:root{{
  --white:#FFFFFF; --small-details:#C4E4DD; --soft-acent:#A3D5CD; --acent:#31706E;
  --decorative:#F0E6D2; --warm-acent:#D2A679; --dark-grey:#3C3C3C;
  --mint-wash:#F4FAF8; --acent-deep:#1B3F3E;
  --fd:'ODA Display','Jost',sans-serif; --ft:'ODA Text','Golos Text',sans-serif;
}}
*{{box-sizing:border-box; margin:0; padding:0}}
html,body{{width:{W}px; height:{H}px}}
body{{
  background:{s['bg']}; color:{s['ink']}; font-family:var(--ft);
  position:relative; overflow:hidden; -webkit-font-smoothing:antialiased;
}}
.glow{{
  position:absolute; width:1200px; height:1200px; border-radius:50%;
  background:radial-gradient(circle,{s['ico']}33,transparent 66%);
  right:-320px; top:-380px; pointer-events:none;
}}
.pad{{position:absolute; inset:0; padding:96px 104px; display:flex; flex-direction:column}}

.logo{{display:flex; flex-direction:column; gap:8px; line-height:1}}
.logo__w{{font-family:var(--fd); font-weight:400; font-size:82px; letter-spacing:.04em}}
.logo__d{{font-size:22px; line-height:1.3; opacity:.72; letter-spacing:.01em}}

/* середину центрируем по вертикали, иначе низ кадра остаётся пустым */
.mid{{margin:auto 0; max-width:1080px}}

.cat{{
  display:inline-flex; align-items:center; gap:18px;
  font-size:32px; letter-spacing:.14em; text-transform:uppercase;
  color:{s['acc']}; font-weight:600;
}}
.cat::before{{content:""; width:64px; height:2px; background:{s['acc']}}}

h1{{
  font-family:var(--fd); font-weight:500; font-size:118px; line-height:1;
  letter-spacing:-.022em; margin:34px 0 0; max-width:15ch;
}}
.acc{{display:block; font-weight:300; color:{s['acc']}; font-size:80px;
  margin-top:14px; letter-spacing:-.01em}}

.pain{{
  font-size:60px; line-height:1.22; color:{s['ink']}; max-width:21ch; margin-top:48px;
}}

.chip{{
  margin-top:52px; display:inline-flex; align-items:center; gap:22px;
  background:{s['chip']}; border:2px solid {s['chipBd']}; color:{s['chipInk']};
  border-radius:999px; padding:30px 52px; font-size:46px; font-weight:600;
}}
.chip svg{{flex:none}}

.foot{{display:flex; align-items:flex-end; justify-content:space-between; gap:40px}}
.fine{{font-size:30px; line-height:1.35; color:{s['fine']}; max-width:34ch}}
.city{{font-family:var(--fd); font-size:42px; font-weight:500; color:{s['acc']};
  white-space:nowrap; letter-spacing:.01em}}

.ico{{
  position:absolute; right:96px; top:50%; transform:translateY(-50%);
  width:600px; height:600px; opacity:.92;
}}
.ico svg{{width:100%; height:100%; overflow:visible}}
.ico svg *{{fill:none; stroke:{s['ico']}; stroke-width:2.2;
  stroke-linecap:round; stroke-linejoin:round; vector-effect:non-scaling-stroke}}
{shot_css}
</style></head><body>
<div class="glow"></div>
<div class="ico"><svg viewBox="0 0 100 100">{icon}</svg></div>
{shot}
<div class="pad">
  <div class="top">
  {logo_svg(s['logo'])}
  {chip_top}
  </div>
  <div class="mid">
    <p class="cat">{ad['cat']} · Краснодар</p>
    <h1>{head}<span class="acc">{ad['accent']}</span></h1>
    <p class="pain">{ad['pain']}</p>
    {chip_html}
  </div>
  <div class="foot">
    <p class="fine">{DISCLAIMER}</p>
    <p class="city">Краснодар</p>
  </div>
</div>
</body></html>"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    fonts = fonts_css()
    tmp = SCRATCH / "avito_tmp"
    tmp.mkdir(exist_ok=True)

    jobs = []
    for ad in ADS:
        f = tmp / f"{ad['n']:02d}.html"
        f.write_text(build_html(ad, fonts), encoding="utf-8")
        jobs.append({"html": str(f), "out": str(OUT / f"avito-{ad['n']:02d}.jpg")})

    (tmp / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")

    shot = tmp / "shot.py"
    shot.write_text(f'''
import json, sys
from playwright.sync_api import sync_playwright
jobs = json.load(open({str(tmp / "jobs.json")!r}, encoding="utf-8"))
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
        args=["--no-sandbox", "--force-color-profile=srgb", "--font-render-hinting=none"])
    pg = b.new_page(viewport={{"width": {W}, "height": {H}}}, device_scale_factor=1)
    for j in jobs:
        pg.goto("file://" + j["html"], wait_until="load")
        pg.wait_for_timeout(320)
        pg.screenshot(path=j["out"], type="jpeg", quality=92)
        print("  " + j["out"].split("/")[-1])
    b.close()
''', encoding="utf-8")

    subprocess.run([sys.executable, str(shot)], check=True)

    total = sum(f.stat().st_size for f in OUT.glob("*.jpg"))
    print(f"\nготово: {len(list(OUT.glob('*.jpg')))} креативов, {total/1024/1024:.1f} МБ, "
          f"{W}×{H} (4:3), JPEG")


if __name__ == "__main__":
    main()
