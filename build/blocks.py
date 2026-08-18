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


def prefix_selector(prelude: str, scope: str) -> str:
    """Дописывает область блока каждому селектору из списка."""
    return ",".join(f"{scope} {p.strip()}" for p in prelude.split(",") if p.strip())


# Служебные селекторы сборщика: в макете ими рисовалась разбивка на блоки,
# в готовый блок им попадать незачем.
JUNK_RE = re.compile(r"\.(blk|phero)\b")


def collect_css(items, used: set, scope: str):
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
                b2, o2, _ = collect_css(inner, used, scope)
                rd, sc = isolate_base(b2, scope)
                rules = ([scope + "{" + ";".join(f"{k}:{v}" for k, v in rd) + "}"] if rd else [])
                rules += sc + o2
                if rules:
                    joined = "\n  ".join(rules)
                    own.append(f"{prelude}{{\n  {joined}\n}}")
                continue
            own.append(rule_text(kind, prelude, body))
            continue
        if JUNK_RE.search(prelude):
            continue
        cls = selector_classes(prelude)
        if is_generic(prelude) and not cls:
            base.append((prelude, body))
        elif cls & used:
            own.append(f"{prefix_selector(prelude, scope)}{{{body}}}")
    return base, own, keyframes


# ─────────────────────────────────────────────────────────────────────
# Изоляция: блок не должен переопределять страницу Тильды
# ─────────────────────────────────────────────────────────────────────

# Свойства уровня страницы, которые на Тильде задаём не мы.
# scroll-behavior — решение для всей страницы, его место в настройках сайта;
# margin у body бессмысленно на <div>.
PAGE_DROP = {"scroll-behavior", "margin"}

DECL_RE = re.compile(r";(?![^()]*\))")


def decls(body: str):
    """Разбирает тело правила на пары свойство-значение."""
    out = []
    for part in DECL_RE.split(body):
        part = part.strip()
        if not part or ":" not in part:
            continue
        prop, _, val = part.partition(":")
        out.append((prop.strip(), val.strip()))
    return out


def isolate_base(base_rules, scope: str):
    """Ограничивает общие правила корнем блока.

    В макете сброс и базовая типографика висят на html, body и голых тегах —
    на своей странице это нормально. На Тильде тот же CSS попадает в общий
    поток и переопределяет штатные блоки: заголовки Тильды получают наш
    шрифт, ссылки теряют фирменный цвет, у абзацев пропадают отступы,
    у картинок появляется display:block. Проверено на стенде build/tilda_sim.py.

    Префикс #oda-bNN.oda-block дописывается ВСЕМ правилам блока одинаково,
    и базовым, и классовым. Одинаково — принципиально: специфичность каждого
    правила растёт на одну и ту же величину, поэтому каскад внутри блока
    остаётся ровно таким, каким был в макете (h1{} по-прежнему слабее
    .hero__title{}), а снаружи любое правило блока получает (1,1,x).

    Такая сила нужна из-за самой Тильды: её таблица содержит
    #allrecords a{color:#ff8562}, #allrecords ul{padding-left:20px} и
    #allrecords b,strong{font-weight:700} — это (1,0,1), и они бьют обычные
    классы. Блок T123 лежит внутри #allrecords, так что без префикса ссылки
    и кнопки блоков перекрашивались бы в коралловый, а списки — уезжали вправо.
    Проверено по tilda-blocks-page68031359.min.css действующего сайта.

    Свойства html и body переносятся на корень блока: фон, цвет и шрифт
    нужны блоку, но не должны доставать до чужой разметки.
    """
    root_decls, scoped = [], []
    for prelude, body in base_rules:
        keep = []
        for part in prelude.split(","):
            part = part.strip()
            if part in (":root", "html", "body"):
                root_decls += [(k, v) for k, v in decls(body) if k not in PAGE_DROP]
            elif part:
                keep.append(f"{scope} {part}")
        if keep:
            scoped.append(f"{','.join(keep)}{{{body}}}")
    return root_decls, scoped


def clean_dlg_ids(html: str) -> str:
    """Убирает служебные id попапа врача, добив недостающие классы.

    Раньше id заменялись на class безусловно — и у элементов, где класс
    уже стоял, получалось по два атрибута class подряд. Это невалидный HTML:
    парсер оставляет первый и молча выбрасывает второй. Классы нужны только
    двум элементам (dlgText и dlgQuotes), у остальных они уже есть.

    id dlgName сохраняется: на него ссылается aria-labelledby, и без него
    попап остаётся без доступного имени для скринридера.
    """
    def fix(mm):
        tag, name = mm.group(0), mm.group(1)
        cls = "dlg__" + name.lower()
        tag = tag.replace(' id="dlg%s"' % name, ' id="oda-dlg-name"' if name == "Name" else "")
        if cls in tag:
            return tag
        if 'class="' in tag:
            return tag.replace('class="', 'class="%s ' % cls, 1)
        return tag.replace("<", "<", 1).replace(">", ' class="%s">' % cls, 1)

    html = re.sub(r'<[a-z0-9]+[^>]*\sid="dlg(Name|Meta|Text|Quotes|Ph|Close|Scrim|Book)"[^>]*>',
                  fix, html)
    return html.replace('aria-labelledby="dlgName"', 'aria-labelledby="oda-dlg-name"')


ROUTE_RE = re.compile(r'href="#(/[^"]*)"')


def real_routes(html: str) -> str:
    """Переводит хеш-маршруты макета в обычные адреса страниц.

    В макете-одностраничке #/uslugi и #/vrachi были условными метками
    будущих страниц и работали через свой роутер. На Тильде роутера нет,
    а страницы имеют обычные пути: браузер считает #/uslugi фрагментом,
    меняет адрес и никуда не переходит — вся навигация в шапке, меню,
    подвале и карточках услуг оказывается мёртвой.
    """
    return ROUTE_RE.sub(lambda m: 'href="' + m.group(1) + '"', html)


METHODS = ["SVF-терапия", "PRP-терапия", "Коллаген-терапия", "ОТК-терапия",
           "Физиотерапия и ЛФК", "УЗИ-диагностика", "Неврология", "Терапия"]


def static_content(html: str, no: str) -> str:
    """Возвращает в разметку то, что раньше существовало только в скрипте.

    Бегущая строка и цифры результатов собирались на лету, поэтому без
    скрипта блок 03 был пустой полосой, а блок 08 — пустыми местами вместо
    3 025 / 1 623 / 757 / 2 750. На Тильде скрипт может и не отработать:
    встроенный браузер мессенджера, блокировщик, ошибка в соседнем блоке.
    """
    if no == "03":
        cells = "".join("<span>" + m + '</span><i class="marquee__dot"></i>'
                        for m in METHODS)
        html = html.replace('class="marquee__track" id="mq"></div>',
                            'class="marquee__track" id="mq"><div class="marquee__row">'
                            + cells + "</div></div>")
    if no == "08":
        def fill(mm):
            return mm.group(1) + format(int(mm.group(2)), ",").replace(",", "\u00a0") + "</p>"
        html = re.sub(r'(<p class="stat__n" data-count="(\d+)">)[^<]*</p>', fill, html)
    return html


def build_id_map(prepared: dict) -> dict:
    """Словари переименования id — по одному на блок.

    Общий он не для красоты: id="zapis" объявлен в блоке 12, а ссылаются
    на него шесть главных кнопок «Записаться на приём» из блоков 01, 02, 04
    и 09 — включая кнопку внутри попапа врача. На Тильде все блоки лежат
    в одном документе, поэтому переименовывать id внутри блока нельзя:
    якорь потеряет цель и кнопки перестанут никуда вести.
    """
    homes = {}
    for no, html in prepared.items():
        for i in set(re.findall(r'\sid="([^"]+)"', html)):
            homes.setdefault(i, []).append(no)

    maps = {}
    for no in prepared:
        m = {}
        for i, blocks in homes.items():
            if i == f"oda-b{no}":
                continue
            stem = i[4:] if i.startswith("oda-") else i
            # id, лежащий сразу в нескольких блоках, — это внутренняя ссылка
            # SVG: логотип стоит и в шапке, и в подвале, и его clipPath
            # обязан быть свой в каждом блоке. Остальные привязываем
            # к блоку-владельцу, чтобы ссылки из соседних блоков не порвались.
            owner = no if len(blocks) > 1 else blocks[0]
            m[i] = f"oda-b{owner}-{stem}"
        maps[no] = m
    return maps


ID_TPLS = ('id="%s"', 'href="#%s"', 'aria-controls="%s"', 'aria-labelledby="%s"',
           'aria-describedby="%s"', 'for="%s"', 'url(#%s)')


def apply_id_map(html: str, script: str, mapping: dict):
    """Переименовывает id и все ссылки на них.

    На своей странице короткие id вроде menu, top или f-tel безопасны.
    На Тильде страница общая: там уже есть свои id и якоря, а второй элемент
    с тем же id ломает и ссылки, и url(#…) внутри SVG — браузер берёт первый
    попавшийся в документе. Логотип лежит сразу в двух блоках, и его clipPath
    как раз попадал под это.
    """
    for old in sorted(mapping, key=len, reverse=True):
        new = mapping[old]
        for tpl in ID_TPLS:
            html = html.replace(tpl % old, tpl % new)
        script = script.replace(f"#{old}", f"#{new}")
    return html, script


# Правки, нужные только на Тильде: в макете эти элементы жили на своей
# странице, внутри записи Тильды у них другие соседи.
TILDA_CSS = {
    "01": """
/* Шапка. В макете она липла к странице, а на Тильде блок 01 — отдельная
   запись высотой ровно с шапку, и position:sticky некуда двигаться:
   шапка уезжает вместе со своим блоком. Поэтому фиксируем её, а место
   в потоке держит распорка .hdr__spacer. Замерено: build/tilda_sim.py. */
#oda-b01.oda-block .hdr{position:fixed; top:0; left:0; right:0; z-index:1000000}
#oda-b01.oda-block .hdr__spacer{height:114px}
/* До выполнения скрипта распорка держит десктопную высоту, и на телефоне
   страница подпрыгивала на 19 px. Мобильное значение задаём сразу. */
@media (max-width:640px){#oda-b01.oda-block .hdr__spacer{height:95px}}

/* Меню поверх слоёв Тильды. Шкала снята с её же таблиц: шапка 990,
   кнопка «наверх» 100000, закрытие бургер-меню 999999, попапы 10000001.
   Поэтому берём выше 999999, но ниже попапов: если клиент откроет
   штатное окно Тильды, оно должно перекрыть наше меню, а не наоборот. */
#oda-b01.oda-block .menu{z-index:1000010}
""",
    "09": """
/* Попап врача поверх меню и всех служебных слоёв Тильды,
   но ниже её собственных попапов (10000001). */
#oda-b09.oda-block .dlg{z-index:1000020}
""",
}


def add_keyframes(css_text: str, keyframes: dict, no: str) -> str:
    """Дописывает @keyframes, если анимация используется, с именем блока.

    Имена @keyframes живут в глобальном пространстве документа: скоуп
    селекторов их не изолирует, а из двух одноимённых наборов побеждает
    последний на странице. У Тильды свои имена (t-menu-burger-anim и прочие)
    и пересечений сегодня нет, но короткие вроде draw или float легко
    встретить в чужом виджете, и тогда анимация блока молча подменится.
    """
    extra = []
    for name, (_prelude, body) in keyframes.items():
        if re.search(r"animation[^;{}]*\b" + re.escape(name) + r"\b", css_text):
            new_name = f"oda-b{no}-{name}"
            css_text = re.sub(r"(animation[^;{}]*?\b)" + re.escape(name) + r"\b",
                              r"\1" + new_name, css_text)
            extra.append(f"@keyframes {new_name}{{{body}}}")
    return css_text + ("\n" + "\n".join(extra) if extra else "")


# ─────────────────────────────────────────────────────────────────────
# Скрипты блоков
# ─────────────────────────────────────────────────────────────────────

REVEAL_JS = """
  /* Появление секций при скролле. Контент спрятан стилем .reveal{opacity:0}
     и показывается только скриптом, поэтому падение здесь означало бы
     не «без анимации», а пустую секцию — и заодно убивало бы весь код ниже:
     попап врача и ленивую загрузку видео. */
  if (!('IntersectionObserver' in window)) {
    root.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('is-in'); });
  } else {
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
  }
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

# Блокировка прокрутки под оверлеем. Инлайновый style.overflow у body — один
# слот на весь документ, и им же пользуется Тильда под своими попапами.
# Затирать его пустой строкой нельзя: закрыв наше меню, мы разблокируем
# страницу под чужим открытым попапом. Поэтому запоминаем и возвращаем.
LOCK_JS = """
  /* Удержание фокуса внутри оверлея. Меню и попап объявлены как
     aria-modal, поэтому фон игнорирует скринридер — но не клавиатура:
     Tab честно уходил на блоки Тильды за затемнением, и видимый фокус
     пропадал где-то под наложением. */
  var trapped = null;
  var onTrapKey = function (e) {
    if (e.key !== 'Tab' || !trapped) return;
    var vis = [];
    Array.prototype.forEach.call(trapped.querySelectorAll(
      'a[href],button:not([disabled]):not([tabindex="-1"]),input:not([disabled]),'
      + 'select,textarea,[tabindex]:not([tabindex="-1"])'), function (el) {
      if (el.offsetParent !== null) vis.push(el);
    });
    if (!vis.length) return;
    var first = vis[0], last = vis[vis.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  var trapFocus = function (el) {
    trapped = el;
    if (el) document.addEventListener('keydown', onTrapKey);
    else document.removeEventListener('keydown', onTrapKey);
  };

  var prevOverflow = null;
  var lockScroll = function (on) {
    if (on) {
      if (prevOverflow === null) prevOverflow = document.body.style.overflow;
      document.body.style.overflow = 'hidden';
    } else if (prevOverflow !== null) {
      document.body.style.overflow = prevOverflow;
      prevOverflow = null;
    }
  };
"""

HEADER_JS = LOCK_JS + """
  /* липкая шапка */
  var hdr = root.querySelector('.hdr');

  /* Распорка держит место фиксированной шапки в потоке страницы.
     Высоту берём только в нерастянутом состоянии: при прокрутке шапка
     ужимается, и синхронная распорка дёргала бы страницу. */
  var spacer = root.querySelector('.hdr__spacer');
  var syncSpacer = function () {
    if (spacer && !hdr.classList.contains('is-stuck')) spacer.style.height = hdr.offsetHeight + 'px';
  };
  syncSpacer();
  window.addEventListener('resize', syncSpacer);
  /* Фирменные шрифты Тильда грузит асинхронно, уже после этого скрипта:
     на системном запасном шапка другой высоты, и распорку надо пересчитать,
     иначе под шапкой останется щель или, наоборот, налезет контент. */
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(syncSpacer);

  /* Шапка фиксированная и перекрывает верх любого якоря на странице —
     и нашего, и тильдовского. scroll-padding-top задаётся один раз
     на документ: другого места, знающего высоту шапки, нет. */
  document.documentElement.style.scrollPaddingTop = (hdr.offsetHeight + 8) + 'px';

  var onScroll = function () { hdr.classList.toggle('is-stuck', window.scrollY > 24); };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* меню */
  var menu = root.querySelector('.menu'), burger = root.querySelector('#oda-burger');
  /* Закрытие вешаем на ВСЕ ссылки панели, а не только на пункты навигации:
     иначе на телефоне самая заметная кнопка «Записаться» уводила на форму,
     оставляя меню раскрытым на весь экран и страницу заблокированной. */
  var links = menu.querySelectorAll('.menu__panel a[href]');
  var navLinks = menu.querySelectorAll('.menu__nav a');
  var setMenu = function (open) {
    menu.classList.toggle('is-open', open);
    burger.setAttribute('aria-expanded', String(open));
    lockScroll(open);
    trapFocus(open ? menu : null);
    navLinks.forEach(function (a, i) { a.style.transitionDelay = open ? (120 + i * 55) + 'ms' : '0ms'; });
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
    /* На своей одностраничке первый экран был почти всей страницей.
       На Тильде главная длинная: без остановки холст перерисовывался бы
       60 раз в секунду и когда пользователь давно ушёл к врачам и отзывам. */
    var visible = true, rafId = null;
    function draw(t) {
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
      ctx.globalAlpha = 1;
      if (visible) rafId = requestAnimationFrame(draw);
    }
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        var on = es[0].isIntersecting;
        if (on && !rafId) rafId = requestAnimationFrame(draw);
        if (!on && rafId) { cancelAnimationFrame(rafId); rafId = null; }
        visible = on;
      }, { threshold: 0 }).observe(cv);
    }
    draw(0);
  } else if (cv) {
    var c2 = cv.getContext('2d'); cv.width = 8; cv.height = 6;
    c2.fillStyle = '#31706E'; c2.fillRect(0, 0, 8, 6);
  }
"""

MARQUEE_JS = """
  /* Бесшовная строка: первый ряд уже лежит в разметке, скрипт его дублирует.
     Раньше оба ряда собирал скрипт, и без него блок был пустой полосой. */
  var track = root.querySelector('.marquee__track');
  var first = track.querySelector('.marquee__row');
  if (first) track.appendChild(first.cloneNode(true));
"""

COUNT_JS = """
  /* счётчики */
  var fmtN = function (n) { return n.toLocaleString('ru-RU').replace(/,/g, ' '); };
  if (!('IntersectionObserver' in window)) {
    root.querySelectorAll('[data-count]').forEach(function (el) {
      el.textContent = fmtN(parseInt(el.getAttribute('data-count'), 10) || 0);
    });
  } else {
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
  }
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
    /* Кнопку заменяем, а не вкладываем в неё iframe: интерактивный контент
       внутри <button> недопустим, и скринридер продолжал бы объявлять
       весь плеер как кнопку «Смотреть видеоотзыв». */
    var wrap = document.createElement('div');
    wrap.className = b.className;
    wrap.appendChild(fr);
    b.parentNode.replaceChild(wrap, b);
  });
"""

DOCTOR_JS_HEAD = LOCK_JS + """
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
    lockScroll(open);
    trapFocus(open ? dlg : null);
    if (open) dlg.querySelector('.dlg__close').focus(); else if (last) last.focus();
  };
  root.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-doc]');
    if (b) setDlg(true, b.getAttribute('data-doc'), b);
    /* CTA внутри попапа ведёт к форме записи. Без закрытия попап оставался
       поверх страницы с заблокированной прокруткой, и до формы было не дойти. */
    if (ev.target.closest('.dlg__close, .dlg__scrim, .dlg__cta a')) setDlg(false);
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

     Вставлять в Тильде: «Другое» → T123 «HTML-код». Только T123.
     В Zero Block → Embed блок не работает: артборд режет содержимое
     по своей высоте, а его transform ломает position:fixed у шапки и меню.

     В настройках записи поставьте отступы сверху и снизу = 0:
     блок несёт свои, иначе интервалы между секциями удвоятся.
{note}
     Блок самодостаточный: свои стили, свой скрипт, картинки вшиты.
     Стили ограничены самим блоком и не задевают остальную страницу.

     Шрифты Involve и AAStetica уже загружены в ваш проект Тильды —
     блок обращается к ним по имени, подключать ничего не нужно.
     ═══════════════════════════════════════════════════════════════ -->
"""


def check_anchors() -> None:
    """Проверяет, что каждый якорь ведёт на существующий элемент.

    Кнопки «Записаться» стоят в пяти блоках, а цель у них одна — форма
    в блоке 12. README разрешает лишние блоки убирать, и как только запись
    с формой удалят, все эти кнопки станут молча ничего не делать.
    Пусть об этом говорит сборка, а не пользователь после публикации.
    """
    ids, links = set(), {}
    for f in sorted(OUT.glob("[0-9][0-9]-*.html")):
        text = f.read_text(encoding="utf-8")
        ids |= set(re.findall(r'\sid="([^"]+)"', text))
        for a in re.findall(r'href="#([^"/][^"]*)"', text):
            links.setdefault(a, set()).add(f.name)
    dead = {a: v for a, v in links.items() if a not in ids}
    if dead:
        for a, where in sorted(dead.items()):
            print(f"  ! якорь #{a} никуда не ведёт: {', '.join(sorted(where))}")
    cross = {a: v for a, v in links.items()
             if a in ids and any(not a.startswith(n.split('-')[0].join(('oda-b', '-')))
                                 for n in v)}
    for a, where in sorted(cross.items()):
        home = a.split("-")[1] if a.startswith("oda-b") else "?"
        outside = sorted(n for n in where if not n.startswith(home))
        if outside:
            print(f"  · якорь #{a} нужен блоку {home}: на него ссылаются "
                  f"{', '.join(outside)}")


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
    frags["01"] = (m.group(0)
                   + '\n\n<div class="hdr__spacer" aria-hidden="true"></div>\n\n'
                   + menu.group(0))
    for sec in re.finditer(r'<(section|footer)[^>]*class="[^"]*\bblk\b[^"]*"[^>]*>.*?</\1>', doc, re.S):
        tag = sec.group(0)
        lbl = re.search(r'<span class="blk__tag"><i>(\d+)</i>', tag)
        if lbl and lbl.group(1) not in frags:
            frags[lbl.group(1)] = tag

    doctors = re.search(r"var DOCTORS = (\{.*?\n  \});", doc, re.S)
    dlg = re.search(r'<div class="dlg" id="dlg".*?\n</div>', doc, re.S)

    OUT.mkdir(exist_ok=True)

    # Первый проход: готовим разметку всех блоков. Переименовывать id можно
    # только когда видна вся страница целиком — ссылки ходят между блоками.
    prepared = {}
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
        html = clean_dlg_ids(html)
        html = html.replace('<div class="dlg" id="dlg"', '<div class="dlg"')
        html = real_routes(html)
        html = static_content(html, no)
        prepared[no] = html

    id_map = build_id_map(prepared)

    for spec in BLOCKS:
        no = spec["no"]
        if no not in prepared:
            continue
        html = prepared[no]

        used = set(re.findall(r'class="([^"]*)"', html))
        used = {c for group in used for c in group.split()} | set(spec.get("extra", ()))
        used |= {"reveal", "is-in"}

        scope = "#oda-b%s.oda-block" % no
        base, own, keyframes = collect_css(items, used, scope)
        root_decls, scoped = isolate_base(base, scope)
        root_decls.append(("box-sizing", "border-box"))
        root_rule = (scope + "{\n  "
                     + "\n  ".join(f"{k}:{v};" for k, v in root_decls) + "\n}")
        css = "\n".join([root_rule] + scoped) + "\n\n" + "\n".join(own)
        css = add_keyframes(css, keyframes, no)
        css += TILDA_CSS.get(no, "")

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
            # Скрипт обходит все копии блока. В Тильде «Копировать блок» —
            # одно нажатие, а getElementById вернул бы только первую копию:
            # вторая осталась бы невидимой, со скрытыми .reveal и мёртвыми
            # кнопками.
            script = (
                "\n<script>\n(function () {\n  'use strict';\n"
                "  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;\n"
                "  Array.prototype.forEach.call("
                "document.querySelectorAll('[data-oda-block=\"%s\"]'), function (root) {\n"
                "%s  });\n})();\n</script>\n" % (no, "".join(js_parts))
            )

        html, script = apply_id_map(html, script, id_map[no])

        note = ("     " + spec["note"] + "\n") if spec.get("note") else ""
        out = (HEAD_TPL.format(no=no, name=spec["name"], note=note)
               + "<style>\n" + css.strip() + "\n</style>\n\n"
               + '<div id="oda-b%s" class="oda-block" data-oda-block="%s">\n' % (no, no) + html + "\n</div>\n"
               + script)

        path = OUT / f"{no}-{spec['slug']}.html"
        path.write_text(out, encoding="utf-8")
        print(f"  {path.name:34s} {len(out)/1024:7.1f} KB")

    check_anchors()
    print(f"\nготово: {len(list(OUT.glob('*.html')))} блоков в {OUT}")


if __name__ == "__main__":
    main()
