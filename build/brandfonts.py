"""Фирменные шрифты ODA: Involve и AAStetica.

Оба шрифта коммерческие, и долгое время в макетах стояли стендины Jost
и Golos Text. Оказалось, покупать ничего не нужно: шрифты уже загружены
в проект Tilda клиента и раздаются с его же CDN — видно в
tilda-blocks-page68031359.min.css действующего сайта.

Отсюда два следствия:
  * блокам на Тильде достаточно правильных имён семейств: 'Involve'
    и 'AAStetica' (без пробела — Тильда зарегистрировала их именно так);
  * растровые креативы можно рендерить настоящими шрифтами, скачав файлы
    в кэш сборки.

Файлы шрифтов в репозиторий не кладём: это лицензионные бинарники клиента,
их место — проект Tilda. Кэш лежит в каталоге сборки и в git не попадает.
"""
import pathlib
import urllib.request

CDN = {
    ("Involve", 500): "https://static.tildacdn.com/tild6661-3637-4332-b538-383561363863/Involve-Medium.woff",
    ("Involve", 600): "https://static.tildacdn.com/tild6237-3661-4362-b165-363331376135/Involve-SemiBold.woff",
    ("AAStetica", 400): "https://static.tildacdn.com/tild3061-3730-4338-b261-356436326336/AA-Stetica-Regular.woff",
    ("AAStetica", 500): "https://static.tildacdn.com/tild3666-3136-4361-b565-643433666236/AA-Stetica-Medium.woff",
}

# Как фирменные семейства встают на роли макета.
# Involve есть только в 500 и 600, AAStetica — в 400 и 500. Этого достаточно:
# запрос на 300 или 400 браузер сведёт к ближайшему начертанию сам,
# а вот подсовывать ему отсутствующий вес нельзя — он нарисует faux bold,
# и буквы поплывут.
ROLES = {"Involve": "ODA Display", "AAStetica": "ODA Text"}


def cache_dir(base: pathlib.Path) -> pathlib.Path:
    d = base / "brand"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch(base: pathlib.Path) -> dict:
    """Скачивает шрифты в кэш. Возвращает {(семейство, вес): путь}."""
    d = cache_dir(base)
    out = {}
    for (fam, weight), url in CDN.items():
        f = d / f"{fam}-{weight}.woff"
        if not f.exists() or f.stat().st_size < 1000:
            try:
                with urllib.request.urlopen(url, timeout=40) as r:
                    f.write_bytes(r.read())
            except Exception as e:                      # сети может не быть
                print(f"  ! {fam} {weight}: {e}")
                continue
        out[(fam, weight)] = f
    return out


def faces_css(files: dict, as_roles: bool = True) -> str:
    """@font-face для скачанных файлов, с data-URI.

    as_roles=True дополнительно объявляет те же файлы под служебными именами
    'ODA Display' и 'ODA Text' — на них завязаны токены макета.
    """
    import base64
    out = []
    for (fam, weight), f in sorted(files.items()):
        b64 = base64.b64encode(f.read_bytes()).decode()
        names = [fam] + ([ROLES[fam]] if as_roles else [])
        for name in names:
            out.append("@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
                       "font-display:swap;src:url(data:font/woff;base64,%s) format('woff')}"
                       % (name, weight, b64))
    return "\n".join(out)


def link_css() -> str:
    """@font-face со ссылками на CDN клиента — без бинарников в файле.

    Только настоящие имена семейств. Служебные 'ODA Display' и 'ODA Text'
    здесь не объявляются намеренно: они остаются за стендинами и работают
    запасным вариантом, если CDN клиента недоступен.
    """
    return "\n".join(
        "@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
        "font-display:swap;src:url(%s) format('woff')}" % (fam, weight, url)
        for (fam, weight), url in sorted(CDN.items()))
