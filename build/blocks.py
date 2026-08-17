#!/usr/bin/env python3
"""Режет собранный макет на отдельные zero-code блоки для Тильды.

Из design/oda-redesign.html вынимается разметка каждого блока, для него
подбирается только нужный CSS (по классам, которые в блоке реально
встречаются) и дописывается свой скрипт. Картинки уже вшиты в макет
как data-URI, поэтому блок получается самодостаточным.

Запуск:  python3 build/blocks.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "design" / "oda-redesign.html"
OUT = ROOT / "blocks"

# ─────────────────────────────────────────────────────────────────────
# Разбор CSS: делим таблицу стилей на верхнеуровневые куски
# ─────────────────────────────────────────────────────────────────────

def split_css(css: str):
    """Возвращает список кусков: ('rule'|'at', селектор/прелюдия, тело)."""
    items, i, n = [], 0, len(css)
    while i < n:
        # комментарии верхнего уровня выбрасываем — они вернутся в блоки отдельно
        if css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = (j + 2) if j >= 0 else n
            continue
        if css[i].isspace():
            i += 1
            continue
        brace = css.find("{", i)
        if brace < 0:
            break
        prelude = css[i:brace].strip()
        depth, j = 1, brace + 1
        while j < n and depth:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
            j += 1
        body = css[brace + 1:j - 1]
        items.append(("at" if prelude.startswith("@") else "rule", prelude, body))
        i = j
    return items


CLASS_RE = re.compile(r"\.(-?[_a-zA-Z][\w-]*)")

# селекторы, которые нужны любому блоку: сброс, токены, базовая типографика
GENERIC = re.compile(
    r"^\s*(\*|:root|html|body|img|svg|a|p|h1|h2|h3|h4|button|input|"
    r"\*::before|\*::after|:focus-visible)\s*(,|$)"
)


def selector_classes(prelude: str) -> set:
    return set(CLASS_RE.findall(prelude))


def is_generic(prelude: str) -> bool:
    return any(GENERIC.match(part.strip()) for part in prelude.split(","))


def rule_text(kind, prelude, body, indent="") -> str:
    return f"{indent}{prelude}{{{body}}}"


def collect_css(items, used: set):
    """Собирает базовые правила и правила, чьи классы есть в блоке."""
    base, own, keyframes = [], [], {}
    for kind, prelude, body in items:
        if kind == "at":
            head = prelude.split()[0].lower()
            if head == "@font-face":
                continue                      # шрифты подключаются один раз в настройках сайта
            if head == "@keyframes":
                keyframes[prelude.split()[-1]] = (prelude, body)
                continue
            if head == "@media":
                inner = split_css(body)
                b2, o2, _ = collect_css(inner, used)
                if b2 or o2:
                    joined = "\n  ".join(b2 + o2)
                    own.append(f"{prelude}{{\n  {joined}\n}}")
                continue
            own.append(rule_text(kind, prelude, body))
            continue
        cls = selector_classes(prelude)
        if is_generic(prelude) and not cls:
            base.append(rule_text(kind, prelude, body))
        elif cls & used:
            own.append(rule_text(kind, prelude, body))
    return base, own, keyframes


def add_keyframes(css_text: str, keyframes: dict) -> str:
    """Дописывает @keyframes, если анимация где-то используется."""
    extra = []
    for name, (prelude, body) in keyframes.items():
        if re.search(r"animation[^;{}]*\b" + re.escape(name) + r"\b", css_text):
            extra.append(f"{prelude}{{{body}}}")
    return css_text + ("\n" + "\n".join(extra) if extra else "")


# ─────────────────────────────────────────────────────────────────────
# Скрипты блоков
# ─────────────────────────────────────────────────────────────────────

REVEAL_JS = """
  /* появление секций при скролле */
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-in');
      io.unobserve(e.target);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });
  root.querySelectorAll('.reveal').forEach(function (el) {
    var sibs = el.parentElement ? el.parentElement.querySelectorAll(':scope > .reveal') : [];
    var i = Array.prototype.indexOf.call(sibs, el);
    if (i > 0) el.style.transitionDelay = Math.min(i, 6) * 80 + 'ms';
    io.observe(el);
  });
  root.querySelectorAll('.reveal .ln').forEach(function (p) {
    if (typeof p.getTotalLength !== 'function') return;
    try { p.style.setProperty('--len', Math.ceil(p.getTotalLength())); } catch (e) {}
  });
"""

MAGNET_JS = """
  /* магнитные кнопки */
  if (!reduce && matchMedia('(hover:hover)').matches) {
    root.querySelectorAll('[data-magnet]').forEach(function (b) {
      b.addEventListener('pointermove', function (ev) {
        var r = b.getBoundingClientRect();
        b.style.transform = 'translate(' + ((ev.clientX - r.left - r.width / 2) / r.width * 9).toFixed(1)
          + 'px,' + ((ev.clientY - r.top - r.height / 2) / r.height * 7).toFixed(1) + 'px)';
      });
      b.addEventListener('pointerleave', function () { b.style.transform = ''; });
    });
  }
"""

HEADER_JS = """
  /* липкая шапка */
  var hdr = root.querySelector('.hdr');
  var onScroll = function () { hdr.classList.toggle('is-stuck', window.scrollY > 24); };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* меню */
  var menu = root.querySelector('.menu'), burger = root.querySelector('#oda-burger');
  var links = menu.querySelectorAll('.menu__nav a');
  var setMenu = function (open) {
    menu.classList.toggle('is-open', open);
    burger.setAttribute('aria-expanded', String(open));
    document.body.style.overflow = open ? 'hidden' : '';
    links.forEach(function (a, i) { a.style.transitionDelay = open ? (120 + i * 55) + 'ms' : '0ms'; });
    if (open) menu.querySelector('.menu__close').focus(); else burger.focus();
  };
  burger.addEventListener('click', function () { setMenu(true); });
  menu.querySelector('.menu__close').addEventListener('click', function () { setMenu(false); });
  menu.querySelector('.menu__scrim').addEventListener('click', function () { setMenu(false); });
  links.forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && menu.classList.contains('is-open')) setMenu(false);
  });
"""

HERO_JS = """
  /* заголовок проявляется по словам */
  root.querySelectorAll('[data-split]').forEach(function (el) {
    var i = 0, html = '';
    Array.prototype.forEach.call(el.childNodes, function (node) {
      if (node.nodeType === 3) {
        node.textContent.split(/(\\s+)/).forEach(function (t) {
          html += /\\S/.test(t)
            ? '<span class="w" style="animation-delay:' + (i++ * 90 + 120) + 'ms">' + t + '</span>' : t;
        });
      } else {
        html += '<span class="w ' + (node.className || '') + '" style="animation-delay:'
          + (i++ * 90 + 120) + 'ms">' + node.textContent + '</span>';
      }
    });
    el.innerHTML = html;
  });

  /* живой градиент */
  var cv = root.querySelector('.hero__canvas');
  if (cv && !reduce) {
    var ctx = cv.getContext('2d'), W = cv.width = 190, H = cv.height = 130;
    var blobs = [
      { c: '#A3D5CD', x: .22, y: .30, r: .46, sx: .00021, sy: .00013, px: 0, py: 1.9 },
      { c: '#C4E4DD', x: .72, y: .24, r: .40, sx: .00016, sy: .00019, px: 2.4, py: .6 },
      { c: '#F0E6D2', x: .62, y: .78, r: .34, sx: .00024, sy: .00011, px: 4.1, py: 3.3 },
      { c: '#1B3F3E', x: .10, y: .86, r: .44, sx: .00013, sy: .00017, px: 1.2, py: 5.0 }
    ];
    (function draw(t) {
      ctx.fillStyle = '#31706E'; ctx.fillRect(0, 0, W, H);
      blobs.forEach(function (b) {
        var x = (b.x + Math.sin(t * b.sx + b.px) * .14) * W;
        var y = (b.y + Math.cos(t * b.sy + b.py) * .13) * H;
        var r = b.r * W * (.9 + Math.sin(t * .00019 + b.px) * .1);
        var g = ctx.createRadialGradient(x, y, 0, x, y, r);
        g.addColorStop(0, b.c); g.addColorStop(1, 'rgba(49,112,110,0)');
        ctx.globalAlpha = .75; ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      });
      ctx.globalAlpha = 1; requestAnimationFrame(draw);
    })(0);
  } else if (cv) {
    var c2 = cv.getContext('2d'); cv.width = 8; cv.height = 6;
    c2.fillStyle = '#31706E'; c2.fillRect(0, 0, 8, 6);
  }
"""

MARQUEE_JS = """
  /* бесшовная бегущая строка: дублируем ряд */
  var methods = ['SVF-терапия', 'PRP-терапия', 'Коллаген-терапия', 'ОТК-терапия',
    'Физиотерапия и ЛФК', 'УЗИ-диагностика', 'Неврология', 'Терапия'];
  var track = root.querySelector('.marquee__track');
  for (var pass = 0; pass < 2; pass++) {
    var row = document.createElement('div');
    row.className = 'marquee__row';
    methods.forEach(function (m) {
      var s = document.createElement('span'); s.textContent = m;
      var d = document.createElement('i'); d.className = 'marquee__dot';
      row.appendChild(s); row.appendChild(d);
    });
    track.appendChild(row);
  }
"""

COUNT_JS = """
  /* счётчики */
  var cio = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      cio.unobserve(e.target);
      var el = e.target, target = parseInt(el.getAttribute('data-count'), 10) || 0;
      var fmt = function (n) { return n.toLocaleString('ru-RU').replace(/,/g, ' '); };
      if (reduce) { el.textContent = fmt(target); return; }
      var t0 = null;
      requestAnimationFrame(function tick(ts) {
        if (t0 === null) t0 = ts;
        var k = Math.min((ts - t0) / 1700, 1);
        el.textContent = fmt(Math.round(target * (1 - Math.pow(1 - k, 3))));
        if (k < 1) requestAnimationFrame(tick);
      });
    });
  }, { threshold: 0.4 });
  root.querySelectorAll('[data-count]').forEach(function (el) { cio.observe(el); });
"""

VIDEO_JS = """
  /* видеоотзыв: плеер Rutube грузится только по клику */
  root.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-rutube]');
    if (!b || b.dataset.loaded) return;
    b.dataset.loaded = '1';
    var fr = document.createElement('iframe');
    fr.src = 'https://rutube.ru/play/embed/' + b.getAttribute('data-rutube') + '/';
    fr.title = 'Видеоотзыв пациента клиники ОДА';
    fr.allow = 'clipboard-write; autoplay; fullscreen';
    fr.setAttribute('allowfullscreen', ''); fr.setAttribute('loading', 'lazy');
    b.appendChild(fr);
  });
"""

DOCTOR_JS_HEAD = """
  /* попап врача */
  var DOCTORS = __DOCTORS__;
  var dlg = root.querySelector('.dlg');
  var last = null;
  var fill = function (k) {
    var d = DOCTORS[k];
    if (!d) return;
    dlg.querySelector('.dlg__name').textContent = d.name;
    /* фото не дублируем в данных — берём его прямо из карточки */
    var card = root.querySelector('[data-doc="' + k + '"]');
    var cimg = card && card.closest('.doc') && card.closest('.doc').querySelector('.doc__ph img');
    var src = d.photo || (cimg && cimg.getAttribute('src'));
    var ph = dlg.querySelector('.dlg__ph');
    ph.innerHTML = src ? '' : '<span class="dlg__mono">' + (d.mono || '') + '</span>';
    if (src) { var im = document.createElement('img'); im.src = src; im.alt = d.name; ph.appendChild(im); }
    dlg.querySelector('.dlg__meta').innerHTML =
      d.tags.map(function (t) { return '<span class="dlg__tag">' + t + '</span>'; }).join('');
    dlg.querySelector('.dlg__text').innerHTML =
      d.text.map(function (t) { return '<p class="dlg__p" style="margin-bottom:10px">' + t + '</p>'; }).join('');
    dlg.querySelector('.dlg__quotes').innerHTML = d.quotes.length
      ? '<div class="dlg__quotes-box"><b>Пациенты говорят</b>' +
        d.quotes.map(function (q) { return '<span>' + q + '</span>'; }).join('') + '</div>' : '';
  };
  var setDlg = function (open, k, trigger) {
    if (open) { fill(k); last = trigger; }
    dlg.classList.toggle('is-open', open);
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) dlg.querySelector('.dlg__close').focus(); else if (last) last.focus();
  };
  root.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-doc]');
    if (b) setDlg(true, b.getAttribute('data-doc'), b);
    if (ev.target.closest('.dlg__close, .dlg__scrim')) setDlg(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && dlg.classList.contains('is-open')) setDlg(false);
  });
"""

# ─────────────────────────────────────────────────────────────────────
# Описание блоков
# ─────────────────────────────────────────────────────────────────────
# extra — классы, которые появляются только из JS и потому не находятся
#         в статической разметке, но их стили блоку нужны

BLOCKS = [
    dict(no="01", slug="shapka-menu", name="Шапка и меню",
         note="Шапка и полноэкранное меню отдаются одним блоком: бургер управляет меню, "
              "разносить их по разным блокам нельзя. Ставьте блок самым первым на странице.",
         extra={"is-stuck", "is-open", "menu", "menu__scrim", "menu__panel", "menu__close",
                "menu__nav", "menu__foot", "hdr", "btn", "btn--primary", "btn__ico", "ln"},
         js=[HEADER_JS]),
    dict(no="02", slug="pervyy-ekran", name="Первый экран",
         extra={"w", "hero__canvas"}, js=[HERO_JS, MAGNET_JS]),
    dict(no="03", slug="metody-stroka", name="Методы — бегущая строка",
         extra={"marquee__row", "marquee__dot", "marquee__track"}, js=[MARQUEE_JS]),
    dict(no="04", slug="o-klinike", name="О клинике «ODA»", js=[REVEAL_JS, MAGNET_JS]),
    dict(no="05", slug="napravleniya", name="Основные направления", js=[REVEAL_JS]),
    dict(no="06", slug="chto-lechim", name="Что лечим / Услуги", js=[REVEAL_JS]),
    dict(no="07", slug="kak-prohodit-lechenie", name="Как проходит лечение", js=[REVEAL_JS]),
    dict(no="08", slug="rezultaty", name="Результаты работы", js=[REVEAL_JS, COUNT_JS]),
    dict(no="09", slug="vrachi", name="Врачи клиники",
         note="Блок содержит попап с биографией. Если врачи выводятся ещё где-то на сайте, "
              "ставьте этот блок один раз — второй попап на странице не нужен.",
         extra={"dlg", "dlg__scrim", "dlg__card", "dlg__close", "dlg__ph", "dlg__body",
                "dlg__name", "dlg__meta", "dlg__tag", "dlg__text", "dlg__p", "dlg__quotes",
                "dlg__quotes-box", "dlg__cta", "dlg__mono", "is-open", "doc__mono"},
         js=[REVEAL_JS, MAGNET_JS, "__DOCTOR_JS__"]),
    dict(no="10", slug="pochemu-vybirayut", name="Почему выбирают нас", js=[REVEAL_JS]),
    dict(no="11", slug="otzyvy", name="Отзывы пациентов", js=[REVEAL_JS, VIDEO_JS]),
    dict(no="12", slug="forma-zapisi", name="Форма записи",
         note="Поля — просто вёрстка. На Тильде замените форму на нативную (блок T-форма) "
              "или пропишите action, иначе заявки никуда не уйдут.",
         js=[REVEAL_JS, MAGNET_JS]),
    dict(no="13", slug="licenzii", name="Лицензии и сертификаты", js=[REVEAL_JS, MAGNET_JS]),
    dict(no="14", slug="kontakty", name="Контакты",
         note="Карта — виджет Яндекса с реальным oid клиники.", js=[REVEAL_JS]),
    dict(no="15", slug="podval", name="Подвал", js=[]),
]

HEAD_TPL = """<!-- ═══════════════════════════════════════════════════════════════
     ODA · Блок {no} — {name}
     Вставлять в Тильде: «Другое» → T123 «HTML-код» (или Zero Block → Embed).
     Блок самодостаточный: свои стили, свой скрипт, картинки вшиты.
{note}
     Шрифты: макет ждёт Involve (заголовки) и AA Stetica (текст).
     Загрузите их в Настройки сайта → Шрифты и цвета → Свои шрифты,
     и они подхватятся сами. Пока их нет, работает системный запасной.
     ═══════════════════════════════════════════════════════════════ -->
"""


def main() -> None:
    if not SRC.exists():
        sys.exit(f"нет собранного макета: {SRC}. Сначала: python3 build/assemble.py")
    doc = SRC.read_text(encoding="utf-8")

    styles = "\n".join(re.findall(r"<style>(.*?)</style>", doc, re.S))
    items = split_css(styles)

    # разметка блоков: шапка+меню, секции главной, подвал
    frags = {}
    m = re.search(r'<header class="hdr blk".*?</header>', doc, re.S)
    menu = re.search(r'<div class="menu blk".*?\n</div>', doc, re.S)
    frags["01"] = m.group(0) + "\n\n" + menu.group(0)
    for sec in re.finditer(r'<(section|footer)[^>]*class="[^"]*\bblk\b[^"]*"[^>]*>.*?</\1>', doc, re.S):
        tag = sec.group(0)
        lbl = re.search(r'<span class="blk__tag"><i>(\d+)</i>', tag)
        if lbl and lbl.group(1) not in frags:
            frags[lbl.group(1)] = tag

    doctors = re.search(r"var DOCTORS = (\{.*?\n  \});", doc, re.S)
    dlg = re.search(r'<div class="dlg" id="dlg".*?\n</div>', doc, re.S)

    OUT.mkdir(exist_ok=True)
    for spec in BLOCKS:
        no = spec["no"]
        html = frags.get(no)
        if not html:
            print(f"  ! блок {no} не найден в макете, пропуск")
            continue

        if no == "09" and dlg:
            html += "\n\n" + dlg.group(0)

        # чистим служебное: метки оверлея и классы разбивки
        html = re.sub(r'\s*<span class="blk__tag">.*?</span>', "", html, flags=re.S)
        html = re.sub(r'\s+class="([^"]*)\bblk\b([^"]*)"', lambda mm: ' class="%s"' % (mm.group(1) + mm.group(2)).strip(), html)
        html = html.replace(' id="burger"', ' id="oda-burger"')
        html = re.sub(r' id="dlg(Name|Meta|Text|Quotes|Ph|Close|Scrim|Book)"',
                      lambda mm: ' class="dlg__%s"' % mm.group(1).lower(), html)
        html = html.replace('<div class="dlg" id="dlg"', '<div class="dlg"')

        used = set(re.findall(r'class="([^"]*)"', html))
        used = {c for group in used for c in group.split()} | set(spec.get("extra", ()))
        used |= {"reveal", "is-in"}

        base, own, keyframes = collect_css(items, used)
        css = "\n".join(base) + "\n\n" + "\n".join(own)
        css = add_keyframes(css, keyframes)

        js_parts = []
        for part in spec["js"]:
            if part == "__DOCTOR_JS__" and doctors:
                # фото берём из карточек, поэтому data-URI из данных вырезаем
                data = re.sub(r"photo: '[^']*'", "photo: null", doctors.group(1))
                js_parts.append(DOCTOR_JS_HEAD.replace("__DOCTORS__", data))
            elif part != "__DOCTOR_JS__":
                js_parts.append(part)

        script = ""
        if js_parts:
            script = (
                "\n<script>\n(function () {\n  'use strict';\n"
                "  var root = document.getElementById('oda-b%s');\n"
                "  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;\n"
                "%s})();\n</script>\n" % (no, "".join(js_parts))
            )

        note = ("     " + spec["note"] + "\n") if spec.get("note") else ""
        out = (HEAD_TPL.format(no=no, name=spec["name"], note=note)
               + "<style>\n" + css.strip() + "\n</style>\n\n"
               + '<div id="oda-b%s" class="oda-block">\n' % no + html + "\n</div>\n"
               + script)

        path = OUT / f"{no}-{spec['slug']}.html"
        path.write_text(out, encoding="utf-8")
        print(f"  {path.name:34s} {len(out)/1024:7.1f} KB")

    print(f"\nготово: {len(list(OUT.glob('*.html')))} блоков в {OUT}")


if __name__ == "__main__":
    main()
