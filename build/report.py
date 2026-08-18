#!/usr/bin/env python3
"""Собирает страницу рекомендаций: подставляет шрифты и картинку-улику."""
import base64
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRATCH = pathlib.Path(
    "/tmp/claude-0/-home-user-Oda/fb292fe8-bb41-5e75-bd52-ea9019078a09/scratchpad"
)
FONTS = SCRATCH / "fonts"

FACES = [("ODA Display", "Jost", 300), ("ODA Display", "Jost", 400),
         ("ODA Display", "Jost", 500), ("ODA Text", "GolosText", 400),
         ("ODA Text", "GolosText", 500), ("ODA Text", "GolosText", 600)]

RANGES = {
    "cyrillic": "U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116",
    "latin": ("U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, "
              "U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, "
              "U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD"),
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
    tpl = (ROOT / "build" / "report.tpl.html").read_text(encoding="utf-8")
    subs = {
        "__FONT_FACES__": fonts_css(),
        "__IMG_EVIDENCE__": "data:image/webp;base64," + b64(SCRATCH / "img3" / "evidence_ai.webp"),
    }
    for k, v in subs.items():
        if k not in tpl:
            sys.exit(f"плейсхолдер {k} не найден")
        tpl = tpl.replace(k, v)
    left = re.findall(r"__[A-Z_]+__", tpl)
    if left:
        sys.exit(f"остались плейсхолдеры: {sorted(set(left))}")
    out = ROOT / "design" / "oda-recommendations.html"
    out.write_text(tpl, encoding="utf-8")
    print(f"{out}  —  {out.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
