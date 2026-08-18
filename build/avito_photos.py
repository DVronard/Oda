"""Целевые фотографии для креативов Авито.

Снимки берём с действующего сайта клиники — как и весь остальной контент.
Файлы в репозиторий не кладём: это фотографии клиента, их место на его же
CDN. Кэш лежит в каталоге сборки и в git не попадает.

Отбирались из всех 33 страниц сайта (71 уникальная картинка), не только
с профильных лендингов. Два типа снимков исключены целиком:

  * фейковые диагностические изображения с зашитым в картинку текстом
    вида «AFTER TREATMENT — significant resolution... successful treatment» —
    это готовая гарантия результата на английском, ФЗ-38 такое запрещает,
    а на русскоязычную аудиторию 50+ подпись и не рассчитана;
  * снимки с водяным знаком «AI生成» («сгенерировано ИИ» по-китайски) —
    та же проблема, что уже описана в RECOMMENDATIONS.md.

Каждый снимок описан вместе с кадрированием: `pos` — object-position
для object-fit:cover (обрезка на глаз плывёт, если не задать точку вручную),
`crop_bottom` — сколько пикселей срезать снизу, если там подпись сайта.
"""
import base64
import io
import pathlib
import urllib.request

PHOTOS = {
    # УЗИ коленного сустава: датчик на колене, на экране срез сустава.
    "knee-uzi": {
        "url": ("https://static.tildacdn.com/tild3534-6632-4661-b266-376435633230/"
                "4e8ed296-9d5d-43b3-a.jpg"),
        "crop_bottom": 46,      # снизу лежит подпись «СКАНИРОВАНИЕ КОЛЕНА»
        "pos": "54% 64%",
        "alt": "Врач проводит УЗИ коленного сустава",
    },
    # Тазобедренный: тёплая консультация — снимков сустава без брака на сайте нет.
    "hip-consult": {
        "url": ("https://static.tildacdn.com/tild3639-3166-4539-b062-666438383161/"
                "affe7ae1-44ee-4a3c-a.jpg"),
        "pos": "50% 85%",   # халат и рука пациентки — без лиц
        "alt": "Врач на приёме",
    },
    # PRP: забор крови в пробирку для плазмотерапии — реальная процедура, без лиц.
    "prp-blood": {
        "url": ("https://static.tildacdn.com/tild3632-3463-4734-b563-313836616133/"
                "photo-1542884841-9f5.jpg"),
        "pos": "42% 55%",
        "alt": "Забор крови для PRP-терапии",
    },
    # ОТК: консультация с записью в карту — предметного фото коллагена на сайте нет.
    # Альтернатива протезу: на столе — анатомическая модель сустава.
    "joint-model": {
        "url": ("https://static.tildacdn.com/tild6132-3861-4333-a263-306132376530/"
                "32db0874-f4ab-438d-9.jpg"),
        "pos": "78% 75%",   # модель сустава стоит на столе справа внизу кадра
        "alt": "На приёме — анатомическая модель коленного сустава",
    },
    # Защемление нерва: врач разбирает с пациенткой карту с зоной боли.
    "nerve-consult": {
        "url": ("https://static.tildacdn.com/tild6661-3134-4263-a433-333338376439/"
                "31f1ab89-e69b-4b15-8.jpg"),
        "pos": "25% 95%",   # руки и планшет с диаграммой, без лиц
        "alt": "Врач показывает пациентке зону боли на диаграмме",
    },
    # Плечевой сустав: инъекция крупным планом, без лиц.
    "shoulder-injection": {
        "url": ("https://static.tildacdn.com/tild3166-3437-4932-b637-663266316436/"
                "photo-1584515979956-.jpg"),
        "pos": "42% 55%",
        "alt": "Врач делает инъекцию в область плечевого сустава",
    },
    # Мениск: УЗИ-датчик на колене и экран с подписями «ХРЯЩ», «МЕНИСК» —
    # кадр взят так, чтобы в него не попали лица.
    "meniscus-uzi": {
        "url": ("https://static.tildacdn.com/tild6533-3763-4934-a130-656636393761/"
                "6474e416-0b9d-47e9-9.jpg"),
        "pos": "50% 68%",
        "alt": "УЗИ коленного сустава с расшифровкой на экране",
    },
    # Локоть/запястье: осмотр руки — предметного фото именно локтя на сайте нет.
    "wrist-exam": {
        "url": ("https://static.tildacdn.com/tild3466-3563-4465-b539-316563363561/"
                "a22b3aba-49e2-4ea3-8.jpg"),
        "pos": "50% 78%",
        "alt": "Врач осматривает руку пациентки",
    },
    # Пяточная шпора: пациент держится за пятку, лицо вне фокуса камеры.
    "heel-pain": {
        "url": ("https://static.tildacdn.com/tild3739-3961-4639-a164-616462633464/"
                "photo-1641465396965-.jpg"),
        "pos": "62% 84%",
        "alt": "Боль в пятке",
    },
    # Бурсит: физиотерапевтическое воздействие на предплечье.
    "physio": {
        "url": ("https://static.tildacdn.com/tild3063-3566-4030-b733-363131663435/"
                "c956f488-f2d1-4a7c-a.jpg"),
        "pos": "30% 82%",
        "alt": "Физиотерапия сустава",
    },
    # Блокада: набор для инъекции крупным планом, без лиц.
    "blockade-kit": {
        "url": ("https://static.tildacdn.com/tild3865-3334-4138-a637-323539383130/"
                "photo-1598300188480-.jpg"),
        "pos": "50% 45%",
        "alt": "Подготовка к инъекционной блокаде",
    },
    # УЗИ суставов: символ точной диагностики — без привязки к конкретному суставу.
    "diagnostics": {
        "url": ("https://static.tildacdn.com/tild3130-3430-4839-b536-366634376538/"
                "photo-1718128120354-.jpg"),
        "pos": "50% 60%",
        "alt": "Точная диагностика",
    },
    # Приём ортопеда: врач и пациент за столом с документами.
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
