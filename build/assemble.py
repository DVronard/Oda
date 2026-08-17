#!/usr/bin/env python3
"""Собирает финальный HTML макета: подставляет шрифты, логотип и фото врачей
как data-URI, чтобы страница была полностью самодостаточной."""
import base64
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(
    "/tmp/claude-0/-home-user-Oda/fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad"
)
FONTS = SCRATCH / "fonts"
IMG = SCRATCH / "img"

# Начертания, которые реально используются в макете.
FONT_FACES = [
    ("ODA Display", "Jost", 300),
    ("ODA Display", "Jost", 400),
    ("ODA Display", "Jost", 500),
    ("ODA Display", "Jost", 600),
    ("ODA Text", "GolosText", 400),
    ("ODA Text", "GolosText", 500),
    ("ODA Text", "GolosText", 600),
    ("ODA Text", "GolosText", 700),
]

RANGES = {
    "cyrillic": "U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116",
    "latin": (
        "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, "
        "U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, "
        "U+2212, U+2215, U+FEFF, U+FFFD"
    ),
}


def b64(path: pathlib.Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def build_fonts() -> str:
    out = []
    for family, file_stem, weight in FONT_FACES:
        for subset, urange in RANGES.items():
            f = FONTS / f"{file_stem}-{weight}-{subset}.woff2"
            if not f.exists():
                sys.exit(f"нет файла шрифта: {f}")
            out.append(
                "@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
                "font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');"
                "unicode-range:%s}" % (family, weight, b64(f), urange)
            )
    return "\n".join(out)


def build_logo() -> str:
    raw = (IMG / "logo2.svg").read_text(encoding="utf-8")
    raw = raw.replace('<?xml version="1.0" encoding="UTF-8"?>', "").strip()
    # уникализируем id, чтобы clip-path не конфликтовал с другими svg на странице
    for gid in set(re.findall(r'id="([^"]+)"', raw)):
        raw = raw.replace(f'id="{gid}"', f'id="oda-{gid}"')
        raw = raw.replace(f"url(#{gid})", f"url(#oda-{gid})")
    raw = raw.replace("<svg ", '<svg class="oda-logo__svg" aria-hidden="true" ', 1)
    return raw


def main() -> None:
    tpl = (ROOT / "build" / "index.tpl.html").read_text(encoding="utf-8")
    tpl += "\n" + (ROOT / "build" / "pages.tpl.html").read_text(encoding="utf-8")
    subs = {
        "__FONT_FACES__": build_fonts(),
        "__LOGO_SVG__": build_logo(),
        "__IMG_HERO__": "data:image/webp;base64," + b64(IMG / "mishchenko_hero.webp"),
        "__IMG_MISHCHENKO__": "data:image/webp;base64," + b64(IMG / "mishchenko_card.webp"),
        "__IMG_PAK__": "data:image/webp;base64," + b64(IMG / "pak_card.webp"),
        "__IMG_PAUTOVA__": "data:image/webp;base64," + b64(IMG / "pautova_card.webp"),
        "__IMG_PAVLOVA__": "data:image/webp;base64," + b64(IMG / "pavlova_card.webp"),
    }
    for key, value in subs.items():
        if key not in tpl:
            sys.exit(f"плейсхолдер {key} не найден в шаблоне")
        tpl = tpl.replace(key, value)

    left = re.findall(r"__[A-Z_]+__", tpl)
    if left:
        sys.exit(f"остались неподставленные плейсхолдеры: {sorted(set(left))}")

    out = ROOT / "design" / "oda-redesign.html"
    out.write_text(tpl, encoding="utf-8")
    print(f"{out}  —  {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
