"""Measure the letters of an offered font, so a design family can fit its texts.

A family sets each text at the largest size that fits, without the font's file: the
file comes from Google Fonts when a slide is drawn. This writes how wide every letter
is, in thousandths of the type size, once for each font and weight a family uses::

    python -m rag_backend.scripts.measure_font_widths "Knewave" 400
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import cast

from playwright.sync_api import sync_playwright

from rag_backend.application.services.carousel_template.families.type_fit import (
    WIDTHS_DIR,
)
from rag_backend.domain.constants import ENCODING_UTF8
from rag_backend.domain.slide_fonts import FAMILIES, FamilyName, font_address

_SIGNS = "\u201c\u201d\u2018\u2019\u2026\u2022\u2013\u2014\u20ac\u2192"
LETTERS = "".join(map(chr, (*range(0x20, 0x7F), *range(0xA1, 0x180)))) + _SIGNS
_NOT_IN_A_NAME = re.compile(r"[^a-z0-9]+")
_MEASURE = """
async ([family, weight, letters]) => {
  const font = `${weight} 1000px "${family}"`;
  const loaded = await document.fonts.load(font, letters);
  if (!loaded.length) throw new Error(`${family} did not load`);
  const pen = document.createElement('canvas').getContext('2d');
  pen.font = font;
  return [...letters].map((letter) => Math.round(pen.measureText(letter).width));
}
"""


def widths_file(family: str, weight: int) -> str:
    """The file name of the widths of ``family`` at ``weight``."""
    return f"{_NOT_IN_A_NAME.sub('-', family.lower())}-{weight}.json"


def measured(family: FamilyName, weight: int) -> dict[str, int]:
    """The width of each letter, in thousandths of the type size."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_content(f'<link rel="stylesheet" href="{font_address(family)}">')
        widths = page.evaluate(_MEASURE, [family, weight, LETTERS])
        browser.close()
    return dict(zip(LETTERS, cast(list[int], widths), strict=True))


def main(arguments: list[str] | None = None, folder: Path = WIDTHS_DIR) -> None:
    """Write the widths of one offered font next to the others."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=sorted(FAMILIES))
    parser.add_argument("weight", type=int)
    given = parser.parse_args(arguments)
    text = json.dumps(measured(given.family, given.weight), ensure_ascii=False)
    (folder / widths_file(given.family, given.weight)).write_text(
        f"{text}\n", encoding=ENCODING_UTF8
    )


if __name__ == "__main__":
    main()


__all__ = ["LETTERS", "main", "measured", "widths_file"]
