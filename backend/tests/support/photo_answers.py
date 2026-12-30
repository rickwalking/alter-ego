"""Answers of the photo libraries, shortened, with made up people and pictures."""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw

Json = dict[str, object]
OPENVERSE_ID = "39d1072b-82d3-4658-82fd-66d4d27da33a"


def picture(size: tuple[int, int] = (330, 420), seed: int = 0) -> bytes:
    """A small JPEG of stripes that differ by ``seed`` and not by ``size``."""
    drawn = Image.new("RGB", (330, 420), (240, 240, 240))
    pen = ImageDraw.Draw(drawn)
    for turn in range(12):
        left = (turn * (37 + seed * 11) + seed * 53) % 330
        pen.rectangle((left, turn * 35, left + 40, turn * 35 + 34), (20, 90, 160))
    written = BytesIO()
    drawn.resize(size).save(written, "JPEG")
    return written.getvalue()


def openverse_image(**changes: object) -> Json:
    """One upright photo of Flickr under CC BY."""
    return {
        "id": OPENVERSE_ID,
        "title": "Vacinas em Guarulhos",
        "url": "https://live.staticflickr.com/65535/1_b.jpg",
        "foreign_landing_url": "https://www.flickr.com/photos/ana/1",
        "creator": "Ana Reis",
        "license": "by",
        "license_version": "2.0",
        "source": "flickr",
        "width": 683,
        "height": 1024,
        "mature": False,
        "unstable__sensitivity": [],
        "tags": [{"name": "saúde"}],
        **changes,
    }


def openverse_page(*images: Json, pages: int = 1) -> Json:
    """One page of Openverse."""
    return {"page": 1, "page_count": pages, "results": list(images)}


def nasa_item(**changes: object) -> Json:
    """One photo of NASA with files of two sizes."""
    start = "https://images-assets.nasa.gov/image/KSC-1/KSC-1~"
    links = [
        {"href": f"{start}orig.jpg", "rel": "canonical"},
        {"href": f"{start}large.jpg", "width": 1920, "height": 1280, "size": 900_000},
        {"href": f"{start}medium.jpg", "width": 1280, "height": 853, "size": 300_000},
        {"href": f"{start}thumb.jpg", "rel": "preview", "width": 640, "height": 427},
    ]
    said = {
        "nasa_id": "KSC-1",
        "title": "Solar Panels",
        "center": "KSC",
        "description": "Workers look at solar panels.",
        "keywords": ["Energy"],
        "photographer": "NASA/Ana Reis",
    }
    links = changes.pop("links", links)
    return {"data": [{**said, **changes}], "links": links}


def nasa_page(*items: Json, more: bool = False) -> Json:
    """One page of NASA's library."""
    links = [{"rel": "next", "href": "http://x", "prompt": "Next"}] if more else []
    return {"collection": {"items": list(items), "links": links}}


def cleveland_work(**changes: object) -> Json:
    """One work of the museum with files of two sizes, their numbers as words."""
    start = "https://openaccess-cdn.clevelandart.org/1/1_"
    return {
        "id": 7,
        "title": "Coffee Pot",
        "share_license_status": "CC0",
        "creators": [{"description": "Ana Reis (Brazilian, 1800–1850)"}],
        "images": {
            "web": _file(f"{start}web.jpg", (900, 890), 100_000),
            "print": _file(f"{start}print.jpg", (3400, 3364), 900_000),
        },
        "url": "https://clevelandart.org/art/1",
        "type": "Silver",
        **changes,
    }


def _file(address: str, size: tuple[int, int], weight: int) -> Json:
    width, height = size
    return {
        "url": address,
        "width": str(width),
        "height": str(height),
        "filesize": str(weight),
    }


def pexels_photo(**changes: object) -> Json:
    """One photo of Pexels."""
    return {
        "id": 9,
        "width": 4000,
        "height": 6000,
        "url": "https://www.pexels.com/pt-br/foto/cafe-9/",
        "photographer": "Ana Reis",
        "alt": "Xícara de café",
        "src": {
            "original": "https://images.pexels.com/photos/9/pexels-photo-9.jpeg",
            "medium": "https://images.pexels.com/photos/9/medium.jpeg",
        },
        **changes,
    }


def pixabay_photo(**changes: object) -> Json:
    """One upright photo of Pixabay."""
    return {
        "id": 8,
        "pageURL": "https://pixabay.com/photos/cafe-8/",
        "tags": "café, xícara",
        "user": "ana",
        "webformatURL": "https://pixabay.com/get/8_640.jpg",
        "largeImageURL": "https://pixabay.com/get/8_1280.jpg",
        "imageWidth": 4000,
        "imageHeight": 6000,
        **changes,
    }


__all__ = [
    "OPENVERSE_ID",
    "cleveland_work",
    "nasa_item",
    "nasa_page",
    "openverse_image",
    "openverse_page",
    "pexels_photo",
    "picture",
    "pixabay_photo",
]
