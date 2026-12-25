"""Constants of the saved covers on the Telegram review.

- ``ap:sc:<run>`` opens the choice; ``ap:sp:<run>:<cover>`` picks a cover, named by
  the first ``COVER_NAME_CHARS`` hexadecimal characters of its id (callback data has
  room for one full id only); ``ap:so:<run>`` goes back to the library photo.
- One message shows ``SAVED_COVERS_SHOWN`` covers, the least used ones.
- ``SAVED_COVER_REWORK_PHASE`` marks the rework the worker applies. Its feedback is
  the chosen cover's id, or empty for the photo.
"""

from __future__ import annotations

SAVED_COVERS_SHOWN = 5
COVER_NAME_CHARS = 12
ALBUM_COVER_WIDTH = 720

KIND_COVERS_OPEN = "sc"
KIND_COVER_PICK = "sp"
KIND_PHOTO_BACK = "so"
CALLBACK_COVERS_OPEN_PREFIX = "ap:sc:"
CALLBACK_COVER_PICK_PREFIX = "ap:sp:"
CALLBACK_PHOTO_BACK_PREFIX = "ap:so:"
CALLBACK_COVER_SUFFIX = ":{cover}"
CALLBACK_SAVED_COVER_PATTERN = (
    r"^ap:(sc|sp|so):"
    r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
    r"(?::([0-9a-f]{12}))?$"
)

BUTTON_CHANGE_COVER = "🖼️ Trocar a capa"
BUTTON_MY_PHOTO = "📸 Usar minha foto"
CAPTION_SAVED_COVER = "Capa {number}"
TEXT_CHOOSE_COVER = (
    "🖼️ Escolha a capa do slide 1. Estas são as capas salvas que você menos usou."
)
TEXT_ONLY_PHOTO = "🖼️ Não há outra capa salva. Você pode voltar para a sua foto."
ANSWER_CHOOSE_COVER = "Escolha uma capa"
ANSWER_SAVED_COVER = "Slide 1: capa salva"
ANSWER_MY_PHOTO = "Slide 1: sua foto"
ANSWER_COVER_GONE = "Esta capa não está mais disponível"

SAVED_COVER_REWORK_PHASE = "saved_cover"

__all__ = [
    "ALBUM_COVER_WIDTH",
    "ANSWER_CHOOSE_COVER",
    "ANSWER_COVER_GONE",
    "ANSWER_MY_PHOTO",
    "ANSWER_SAVED_COVER",
    "BUTTON_CHANGE_COVER",
    "BUTTON_MY_PHOTO",
    "CALLBACK_COVERS_OPEN_PREFIX",
    "CALLBACK_COVER_PICK_PREFIX",
    "CALLBACK_COVER_SUFFIX",
    "CALLBACK_PHOTO_BACK_PREFIX",
    "CALLBACK_SAVED_COVER_PATTERN",
    "CAPTION_SAVED_COVER",
    "COVER_NAME_CHARS",
    "KIND_COVERS_OPEN",
    "KIND_COVER_PICK",
    "KIND_PHOTO_BACK",
    "SAVED_COVERS_SHOWN",
    "SAVED_COVER_REWORK_PHASE",
    "TEXT_CHOOSE_COVER",
    "TEXT_ONLY_PHOTO",
]
