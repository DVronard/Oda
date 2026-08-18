"""Целевые фотографии для креативов Авито.

Снимки берём с действующего сайта клиники — как и весь остальной контент.
Файлы в репозиторий не кладём: это фотографии клиента, их место на его же
CDN. Кэш лежит в каталоге сборки и в git не попадает.

Каждый снимок описан вместе с кадрированием: у исходников с сайта снизу
бывает наложенная подпись, а фокус кадра почти никогда не совпадает
с центром — по умолчанию object-fit обрезал бы не то.
"""
import base64
import io
import pathlib
import urllib.request

PHOTOS = {
    # УЗИ коленного сустава: датчик на колене, на экране срез сустава.
    # Лиц в кадре нет — для модерации Авито это заметно спокойнее портретов.
    "knee-uzi": {
        "url": ("https://static.tildacdn.com/tild3534-6632-4661-b266-376435633230/"
                "4e8ed296-9d5d-43b3-a.jpg"),
        "crop_bottom": 46,      # снизу лежит подпись «СКАНИРОВАНИЕ КОЛЕНА»
        "alt": "Врач проводит УЗИ коленного сустава",
    },
}


def cache_dir(base: pathlib.Path) -> pathlib.Path:
    d = base / "photos"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch(base: pathlib.Path, key: str):
    """Скачивает снимок в кэш и отдаёт путь либо None, если сети нет."""
    spec = PHOTOS[key]
    f = cache_dir(base) / (key + ".jpg")
    if not f.exists() or f.stat().st_size < 2000:
        try:
            req = urllib.request.Request(spec["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                f.write_bytes(r.read())
        except Exception as e:
            print(f"  ! фото {key}: {e}")
            return None
    return f


def data_uri(base: pathlib.Path, key: str, width: int = 1024):
    """Готовый data:URI: подпись сайта срезана, ширина приведена к макету."""
    from PIL import Image
    f = fetch(base, key)
    if not f:
        return None
    spec = PHOTOS[key]
    im = Image.open(f).convert("RGB")
    w, h = im.size
    im = im.crop((0, 0, w, h - spec.get("crop_bottom", 0)))
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
