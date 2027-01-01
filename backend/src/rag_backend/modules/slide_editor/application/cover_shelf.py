"""The pictures a company chose for the cover of a carousel that does not exist yet.

Each company has a folder of its own, named after a hash of its key, so a name from
another company finds nothing. The carousel gets a copy when it is created; what nobody
used is removed after a day.
"""

from __future__ import annotations

import hashlib
import os
import time
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from rag_backend.domain.models.slide_look import chosen_file
from rag_backend.modules.slide_editor.application.pictures import (
    CREDIT_SUFFIX,
    NewPicture,
    credit_beside,
    write_picture,
)

_FOLDER = "company-covers"
_KEPT_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class CoverShelf:
    """The pictures of one company that wait for their carousel."""

    root: Path

    @classmethod
    def of_company(cls, carousels: Path, company: str) -> CoverShelf:
        """The shelf of ``company``, beside the folders of the carousels."""
        name = hashlib.sha256(company.encode()).hexdigest()
        return cls(carousels / _FOLDER / name)

    def keep(self, new: NewPicture) -> Path:
        """Keep a picture for a day; returns its file."""
        self.root.mkdir(parents=True, exist_ok=True)
        file = self.root / chosen_file(write_picture(self.root, new))
        os.utime(file)
        self._tidy(file.parent)
        return file

    def find(self, picture: str) -> NewPicture | None:
        """The picture with its credit; None when this company does not keep it."""
        file = self.root / chosen_file(picture)
        try:
            return NewPicture(file.read_bytes(), file.suffix, credit_beside(file))
        except FileNotFoundError:
            return None

    @staticmethod
    def _tidy(folder: Path) -> None:
        """Remove old pictures, each before its credit."""
        oldest = time.time() - _KEPT_SECONDS
        pictures = [each for each in folder.iterdir() if each.suffix != CREDIT_SUFFIX]
        for file in pictures:
            with suppress(FileNotFoundError):
                if file.stat().st_mtime < oldest:
                    file.unlink()
                    file.with_suffix(CREDIT_SUFFIX).unlink()


__all__ = ["CoverShelf"]
