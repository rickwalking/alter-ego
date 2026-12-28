"""The version of a picture file, for its address."""

from __future__ import annotations

import os
from pathlib import Path

from rag_backend.domain.constants.pictures import PICTURE_VERSION_QUERY


def version_of(stat: os.stat_result) -> str:
    """Changes whenever the file is written again."""
    return f"{stat.st_mtime_ns}-{stat.st_size}"


def picture_version(file: Path | None) -> str | None:
    """The version of ``file``; None when there is no such file."""
    if file is None:
        return None
    try:
        return version_of(file.stat())
    except OSError:
        return None


def with_version(address: str, file: Path | None) -> str:
    """``address`` with the version of ``file``; as it is when there is no file."""
    version = picture_version(file)
    if version is None:
        return address
    separator = "&" if "?" in address else "?"
    return f"{address}{separator}{PICTURE_VERSION_QUERY}={version}"


__all__ = ["picture_version", "version_of", "with_version"]
