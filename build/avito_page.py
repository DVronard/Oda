#!/usr/bin/env python3
"""Собирает страницу с 20 креативами Авито на утверждение."""
import base64
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG = ROOT / "avito"
SCRATCH = pathlib.Path(
    "/tmp/claude-0/-home-user-Oda/fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad"
)
FONTS = SCRATCH / "fonts"

from avito import ADS  # noqa: E402  — данные креативов лежат рядом

FACES = [("ODA Display", "Jost", 400), ("ODA Display", "Jost", 500),
         ("ODA Text", "GolosText", 400), ("ODA Text", "GolosText", 600)]
RANGES = {
    "cyrillic": "U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116",
    "latin": ("U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, "
              "U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, "
              "U+2212, U+2215, U+FEFF, U+FFFD"),
}

# заголовки объявлений из медиаплана — чтобы креатив был виден рядом со своим текстом
TITLES = {
    1: "Лечение коленного сустава без операции. Артроз",
    2: "Лечение тазобедренного сустава без операции",
    3: "SVF-терапия суставов. Лечение стволовыми клетками",
    4: "PRP-терапия суставов. Плазмотерапия, уколы",
    5: "Коллагеновая ОТК-терапия суставов и связок",
    6: "Альтернатива замене сустава. Укол вместо протеза",
    7: "Лечение грыжи позвоночника без операции",
    8: "Лечение протрузии дисков. Боль в пояснице",
    9: "Защемление нерва, корешковый синдром. Лечение",
    10: "Боль в шее и головная боль. Приём невролога",
    11: "Лечение плечевого сустава. Периартрит, тендинит",
    12: "Лечение мениска колена без операции",
    13: "Киста Бейкера. Лечение без операции и пункции",
    14: "Локоть теннисиста, эпикондилит. Лечение",
    15: "Пяточная шпора, плантарный фасциит. Лечение",
    16: "Бурсит сустава. Лечение без операции",
    17: "Блокада сустава и позвоночника. Снять острую боль",
    18: "УЗИ суставов с расшифровкой в день обращения",
    19: "Приём травматолога-ортопеда + УЗИ бесплатно",
    20: "Приём невролога. Лечение боли в спине",
}


def b64(p: pathlib.Path) -> str:
    return base64.b64encode(p.read_bytes()).decode("ascii")


def fonts_css() -> str:
    out = []
    for fam, stem, w in FACES:
        for subset, urange in RANGES.items():
            f = FONTS / f"{stem}-{w}-{subset}.woff2"
            if not f.exists():
                sys.exit(f"нет шрифта: {f}")
            out.append("@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
                       "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');"
                       "unicode-range:%s}" % (fam, w, b64(f), urange))
    return "\n".join(out)


def main() -> None:
    cards = []
    for ad in ADS:
        n = ad["n"]
        jpg = IMG / f"avito-{n:02d}.jpg"
        if not jpg.exists():
            sys.exit(f"нет файла {jpg}. Сначала: python3 build/avito.py")
        size_kb = jpg.stat().st_size / 1024
        cards.append(f"""
  <figure class="card">
    <img src="data:image/jpeg;base64,{b64(jpg)}" width="1920" height="1440"
         alt="Креатив {n}: {ad['t'].replace('<br>', ' ')}" loading="lazy">
    <figcaption>
      <p class="num">Объявление {n}</p>
      <p class="ttl">{TITLES[n]}</p>
      <p class="meta">avito-{n:02d}.jpg · 1920×1440 · {size_kb:.0f} КБ</p>
    </figcaption>
  </figure>""")

    html = f"""<title>Креативы ОДА для Авито</title>
<style>
{fonts_css()}
:root{{
  --white:#FFFFFF; --small-details:#C4E4DD; --soft-acent:#A3D5CD; --acent:#31706E;
  --decorative:#F0E6D2; --warm-acent:#D2A679; --neutral:#E0E0E0; --dark-grey:#3C3C3C;
  --mint-wash:#F4FAF8; --acent-deep:#1B3F3E; --ink-soft:#6A6A6A;
  --fd:'ODA Display','Jost',system-ui,sans-serif;
  --ft:'ODA Text','Golos Text',system-ui,sans-serif;
}}
*,*::before,*::after{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%; overflow-x:clip}}
body{{margin:0; background:var(--white); color:var(--dark-grey);
  font-family:var(--ft); font-size:17px; line-height:1.6; -webkit-font-smoothing:antialiased}}
img{{max-width:100%; height:auto; display:block}}
:focus-visible{{outline:3px solid var(--warm-acent); outline-offset:3px}}
.wrap{{width:min(100% - 40px, 1240px); margin-inline:auto}}

.top{{background:var(--acent); color:#fff; padding:clamp(40px,6vw,72px) 0}}
.top h1{{font-family:var(--fd); font-weight:400; font-size:clamp(30px,5vw,54px);
  line-height:1.05; letter-spacing:-.02em; margin:0 0 16px; text-wrap:balance}}
.top h1 em{{font-style:normal; color:var(--decorative)}}
.top p{{margin:0; color:rgba(255,255,255,.86); max-width:64ch}}
.eyebrow{{font-size:12px; font-weight:600; letter-spacing:.16em; text-transform:uppercase;
  color:var(--small-details); display:flex; align-items:center; gap:12px; margin:0 0 18px}}
.eyebrow::before{{content:""; width:28px; height:1px; background:var(--warm-acent)}}

.specs{{background:var(--mint-wash); border-bottom:1px solid var(--small-details);
  padding:24px 0; font-size:15px}}
.specs ul{{margin:0; padding:0; list-style:none; display:flex; flex-wrap:wrap; gap:10px 12px}}
.specs li{{background:#fff; border:1px solid var(--small-details); border-radius:999px;
  padding:9px 18px}}
.specs b{{font-family:var(--fd); font-weight:500; color:var(--acent)}}

.grid{{display:grid; grid-template-columns:repeat(2,minmax(0,1fr));
  gap:clamp(20px,3vw,34px); padding:clamp(34px,5vw,56px) 0}}
.card{{margin:0; border:1px solid var(--neutral); border-radius:18px; overflow:hidden;
  background:#fff; transition:box-shadow .4s, transform .4s}}
.card:hover{{transform:translateY(-4px); box-shadow:0 16px 42px rgba(49,112,110,.13)}}
figcaption{{padding:18px 22px 22px}}
.num{{margin:0 0 6px; font-size:12px; font-weight:600; letter-spacing:.12em;
  text-transform:uppercase; color:var(--warm-acent)}}
.ttl{{margin:0 0 8px; font-family:var(--fd); font-size:19px; font-weight:500;
  color:var(--acent); line-height:1.25}}
.meta{{margin:0; font-size:13.5px; color:var(--ink-soft);
  font-variant-numeric:tabular-nums}}

.note{{background:var(--decorative); border-radius:18px; padding:clamp(22px,3vw,32px);
  margin:0 0 clamp(34px,5vw,52px)}}
.note h2{{font-family:var(--fd); font-weight:500; color:var(--acent); margin:0 0 12px;
  font-size:clamp(20px,2.4vw,26px)}}
.note ul{{margin:0; padding:0; list-style:none; max-width:76ch}}
/* маркер абсолютом, а не флексом: при display:flex ведущий <b> становится
   отдельной колонкой и текст ломается на две */
.note li{{position:relative; padding-left:22px; margin-bottom:10px}}
.note li::before{{content:""; position:absolute; left:0; top:.62em;
  width:6px; height:6px; border-radius:50%; background:var(--acent)}}
.note li:last-child{{margin-bottom:0}}

@media (max-width:760px){{.grid{{grid-template-columns:1fr}}}}
@media (prefers-reduced-motion:reduce){{*{{transition-duration:.001ms !important}}}}
</style>

<header class="top">
  <div class="wrap">
    <p class="eyebrow">Медицинский центр ODA · Краснодар</p>
    <h1>20 креативов <em>для Авито</em></h1>
    <p>По одному на каждое объявление из медиаплана. Палитра, шрифты и иконки —
      из брендбука. Формат и содержание — под требования Авито.</p>
  </div>
</header>

<section class="specs">
  <div class="wrap">
    <ul>
      <li><b>1920×1440</b> — рекомендованный размер</li>
      <li><b>4:3</b> — горизонтальный формат</li>
      <li><b>JPEG</b>, до 155 КБ на файл</li>
      <li><b>20</b> разных макетов, без дублей</li>
      <li>Без телефонов, ссылок и адресов</li>
      <li>С предупреждением о противопоказаниях</li>
    </ul>
  </div>
</section>

<main class="wrap">
  <div class="note" style="margin-top:clamp(34px,5vw,56px)">
    <h2>На что смотреть при утверждении</h2>
    <ul>
      <li><b>Шрифты — стендины.</b> Involve и AA Stetica коммерческие, у меня их нет.
        Сейчас стоят близкие по характеру Jost и Golos Text. Пришлёте файлы —
        перерисую все 20 одной командой.</li>
      <li><b>Людей на креативах нет намеренно.</b> Часть фотографий на сайте
        с водяным знаком нейросети, а модерация Авито к людям на фото придирчива.
        Типографика с иконками из брендбука проходит спокойнее и выглядит дороже стока.</li>
      <li><b>Адрес и телефон на картинки не выносил</b> — Авито считает контактные
        данные на фото поводом для снятия объявления. Оставлен только город.</li>
      <li><b>Формулировки проверены по вашему юрчеклисту:</b> нет гарантий результата,
        нет отзывов, нет «врачи рекомендуют». «Приём и УЗИ — 0 ₽» — как в медиаплане.</li>
      <li><b>Цифры на макетах</b> — 2 750 пациентов, эффект 2–5 лет, стаж 8–20 лет —
        должны быть подтверждаемы документами клиники, как отмечено в чеклисте.</li>
    </ul>
  </div>

  <div class="grid">{"".join(cards)}
  </div>
</main>
"""
    out = ROOT / "design" / "oda-avito.html"
    out.write_text(html, encoding="utf-8")
    print(f"{out}  —  {out.stat().st_size/1024/1024:.1f} МБ")


if __name__ == "__main__":
    main()
