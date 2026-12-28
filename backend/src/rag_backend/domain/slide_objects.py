"""The object drawn on a slide: a key from a fixed library and what its labels say.

The model only picks a key and writes short label texts; the template draws them. One
choice serves both languages, so PT and EN always show the same object.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

VISUAL_KEY = "visual"
VISUAL_OBJECT = "object"
VISUAL_LABELS = "labels"
VISUAL_BY_POINT = "by_point"
"""Set by the editor: each label is that of the point at its place, even if empty."""
LABELLED_POINTS = "tags"
"""The choice of a slide whose points have a label each."""
LABEL_MAX_CHARS = 18
LABELS_MAX = 3
_LANGUAGES = ("pt", "en")
_KEY_MAX_CHARS = 40
_STRAIGHT_QUOTES = str.maketrans("\u2018\u2019\u201c\u201d", "''\"\"")
_WRITABLE = re.compile(r"[ -~\u00a1-\u00ac\u00ae-\u00ff]+")


@dataclass(frozen=True)
class SlideObject:
    """One drawing of the library, and what each of its labels is for."""

    key: str
    meaning: str
    labels: tuple[str, ...]
    max_chars: int = LABEL_MAX_CHARS


SLIDE_OBJECTS: tuple[SlideObject, ...] = (
    SlideObject(
        "lunchbox",
        "lancheira com etiqueta de nome: algo que é de alguém, ou mudou de dono",
        ("o nome atual", "o nome antigo, que aparece riscado"),
        max_chars=10,
    ),
    SlideObject(
        "mugs",
        "três canecas com nome: pessoas diferentes, escolha entre pessoas",
        ("primeira pessoa", "segunda pessoa", "terceira pessoa"),
        max_chars=8,
    ),
    SlideObject(
        "torn_label",
        "etiqueta rasgada em duas: uma divisão, um conflito, uma falta",
        ("a primeira parte", "a segunda parte"),
        max_chars=12,
    ),
    SlideObject(
        "folder",
        "pasta de documentos com uma etiqueta do lado de fora: o que fica fora de algo",
        ("o que está dentro da pasta", "o que ficou fora"),
    ),
    SlideObject(
        "envelope",
        "envelope endereçado: avisar, pedir ou mandar por escrito",
        ("para quem vai",),
    ),
    SlideObject(
        "sheet",
        "folha de formulário com um campo marcado: ler ou preencher um documento",
        ("o que está escrito no campo",),
    ),
    SlideObject(
        "keys", "molho de chaves com etiqueta: casa, acesso, posse", ("a etiqueta",)
    ),
    SlideObject(
        "notebook", "caderno com etiqueta: anotar, registrar, lembrar", ("a capa",)
    ),
    SlideObject(
        "drawer",
        "gaveta entreaberta com papéis: algo guardado, esquecido ou perdido",
        ("a etiqueta da gaveta", "o papel que aparece"),
    ),
    SlideObject(
        "phone",
        "telefone com uma mensagem escrita: ligar, falar, confirmar",
        ("a mensagem",),
    ),
    SlideObject(
        "calendar",
        "folha de calendário: prazo, data, tempo que passa",
        ("o prazo ou a data",),
    ),
    SlideObject(
        "coat_hook",
        "dois ganchos de parede com nome: lugar de cada um, lugar vazio",
        ("o gancho ocupado", "o gancho vazio"),
        max_chars=12,
    ),
)
OBJECT_KEYS: frozenset[str] = frozenset(item.key for item in SLIDE_OBJECTS)
_LIMITS = {item.key: item.max_chars for item in SLIDE_OBJECTS}


def object_choices() -> tuple[str, ...]:
    """The library as the lines a prompt lists: key, meaning, labels and their limit."""
    return tuple(
        f"{item.key}: {item.meaning}. Labels: {'; '.join(item.labels)} "
        f"(até {item.max_chars} caracteres)"
        for item in SLIDE_OBJECTS
    )


def _written(text: object) -> str:
    """The text on one line, with quotes the handwriting font can be asked for."""
    return " ".join(str(text or "").translate(_STRAIGHT_QUOTES).split())


def written_label(text: object) -> str:
    """``text`` as the handwriting can write it: without an emoji and the like."""
    return _written("".join(_WRITABLE.findall(_written(text))))


def _label_of_point(raw: object) -> dict[str, str]:
    """Both languages of a point's own label; each may be empty."""
    given = raw if isinstance(raw, Mapping) else {}
    return {language: written_label(given.get(language)) for language in _LANGUAGES}


def _label(raw: object, limit: int) -> dict[str, str] | None:
    """Both languages of one label, or None when either is missing or unusable.

    Unusable is too long, or a character the handwriting cannot draw, like an emoji.
    """
    if not isinstance(raw, Mapping):
        return None
    texts = {language: _written(raw.get(language)) for language in _LANGUAGES}
    fits = all(
        len(text) <= limit and _WRITABLE.fullmatch(text) for text in texts.values()
    )
    return texts if fits else None


def clean_visual(raw: object) -> dict[str, object] | None:
    """The object choice in ``raw``, or None when it names no object.

    The key is kept even when the library lacks it, so the template can report it. The
    labels stop at the first unusable one: each has a place, and a later text must not
    move into it.
    """
    if not isinstance(raw, Mapping):
        return None
    key = raw.get(VISUAL_OBJECT)
    if not isinstance(key, str) or not key.strip():
        return None
    given = raw.get(VISUAL_LABELS)
    if raw.get(VISUAL_BY_POINT) is True and key.strip() == LABELLED_POINTS:
        return {
            VISUAL_OBJECT: LABELLED_POINTS,
            VISUAL_LABELS: [
                _label_of_point(item)
                for item in (given if isinstance(given, list) else [])
            ],
            VISUAL_BY_POINT: True,
        }
    limit = _LIMITS.get(key.strip(), LABEL_MAX_CHARS)
    labels: list[dict[str, str]] = []
    for item in given[:LABELS_MAX] if isinstance(given, list) else []:
        label = _label(item, limit)
        if label is None:
            break
        labels.append(label)
    return {VISUAL_OBJECT: key.strip()[:_KEY_MAX_CHARS], VISUAL_LABELS: labels}


def with_visual(
    record: dict[str, object], source: Mapping[str, object]
) -> dict[str, object]:
    """``record`` with the object choice of ``source``, when it has one."""
    visual = clean_visual(source.get(VISUAL_KEY))
    return record if visual is None else {**record, VISUAL_KEY: visual}


def label_texts(visual: object, language: str) -> tuple[str, ...]:
    """The handwritten texts of an object choice, in English or in Portuguese.

    The label of a point that has none is empty.
    """
    labels = (clean_visual(visual) or {}).get(VISUAL_LABELS)
    locale = _LANGUAGES[language == _LANGUAGES[1]]
    return (
        tuple(str(label[locale]) for label in labels)
        if isinstance(labels, list)
        else ()
    )


__all__ = [
    "LABELLED_POINTS",
    "LABELS_MAX",
    "LABEL_MAX_CHARS",
    "OBJECT_KEYS",
    "SLIDE_OBJECTS",
    "VISUAL_BY_POINT",
    "VISUAL_KEY",
    "VISUAL_LABELS",
    "VISUAL_OBJECT",
    "SlideObject",
    "clean_visual",
    "label_texts",
    "object_choices",
    "with_visual",
    "written_label",
]
