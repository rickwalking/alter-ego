"""Constants for the covers the autopilot finds itself (ADR-0043).

A run about news, or one whose topic carries ``cover_search``, never starts with a
picture of a person that was generated or saved. Its slide 1 shows the source's own
screenshot, else a photo of a free library, else a designed cover. The reason code and
the field names are public (``docs/architecture/grokbot-found-covers.md``).

- Pixabay asks that its interface serves people, not programs, so it is never asked.
  NASA and the museum have next to nothing on technology news and rules of their own.
- Openverse takes about ten searches a day from everybody together, so a run asks it
  once, only after the other libraries had nothing.
- The photos are looked at in one question; one of them is a sign with a number, so a
  model that cannot see is noticed.
"""

from __future__ import annotations

FIELD_COVER_KEYWORDS_TEMPLATE = "cover_search.keywords[{index}].{language}"
REASON_COVER_KEYWORDS_INVALID = "cover_keywords_invalid"
KEYWORD_SETS_MAX = 4
KEYWORD_MIN_CHARS = 2
KEYWORD_MAX_CHARS = 60

TABLE_FOUND_COVERS = "autopilot_found_covers"
FK_FOUND_COVER_TOPIC = "fk_autopilot_found_covers_topic"
COVER_CHOICE_MAX_CHARS = 16

PHOTOS_PER_SEARCH = 6
LIBRARY_TRIES = 2
LIBRARY_PAUSE_SECONDS = 4.0
PHOTOS_LOOKED_AT_MAX = 20
PHOTOS_KEPT_MAX = 4
PHOTO_SWITCHES_MAX = 3
COVERS_REMEMBERED = 30
FIND_MAX_SECONDS = 150.0

KIND_FOUND_PHOTO = "fp"
KIND_FOUND_DESIGNED = "fd"
KIND_FOUND_OWN = "fo"
CALLBACK_PHOTO_PREFIX = "ap:fp:"
CALLBACK_DESIGNED_PREFIX = "ap:fd:"
CALLBACK_OWN_PREFIX = "ap:fo:"
CALLBACK_FOUND_PATTERN = (
    r"^ap:(fp|fd|fo):"
    r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$"
)
BUTTON_OTHER_PHOTO = "🔎 Outra foto"
BUTTON_SOME_PHOTO = "🔎 Usar uma foto livre"
BUTTON_DESIGNED = "🎨 Capa desenhada"
BUTTON_OWN_PHOTO = "📸 Minha foto"
ANSWER_OTHER_PHOTO = "Slide 1: outra foto"
ANSWER_DESIGNED = "Slide 1: capa desenhada"
ANSWER_OWN_PHOTO = "Slide 1: sua foto"
TEXT_COVER_PHOTO = "🖼️ Capa: foto de {author} · {licence}\n{page}"
TEXT_COVER_SCREENSHOT = "🖼️ Capa: print da fonte ({credit})."
TEXT_COVER_DESIGNED = "🖼️ Capa desenhada, sem pessoas. Nenhuma foto livre em uso."
TEXT_COVER_CHOSEN = "🖼️ Capa escolhida por você."
TEXT_LICENCE_NOTE = (
    "O crédito já está no slide 1. A licença vale para a foto, não para marcas ou "
    "pessoas que aparecem nela."
)
TEXT_RIGHTS_NOTE = (
    "⚠️ Direitos: a licença libera a foto, mas não a imagem da pessoa. Para divulgar "
    "uma empresa no Brasil, pode ser preciso a autorização de quem aparece. A foto "
    "não pode dar a entender que uma pessoa, uma marca ou o banco de fotos apoia a "
    "empresa. Ao aprovar, você confirma que a empresa pode usar esta imagem."
)

LOG_FOUND_COVER = "autopilot.found_cover"
LOG_FOUND = "searched"
LOG_BLIND = "model_did_not_see"
LOG_LIBRARY_SILENT = "library_silent"
LOG_MODEL_FAILED = "model_failed"
LOG_TAKEN = "photo_taken"
LOG_NOT_TAKEN = "photo_not_taken"
LOG_SEARCH_LOST = "search_failed"

__all__ = [
    "ANSWER_DESIGNED",
    "ANSWER_OTHER_PHOTO",
    "ANSWER_OWN_PHOTO",
    "BUTTON_DESIGNED",
    "BUTTON_OTHER_PHOTO",
    "BUTTON_OWN_PHOTO",
    "BUTTON_SOME_PHOTO",
    "CALLBACK_DESIGNED_PREFIX",
    "CALLBACK_FOUND_PATTERN",
    "CALLBACK_OWN_PREFIX",
    "CALLBACK_PHOTO_PREFIX",
    "COVERS_REMEMBERED",
    "COVER_CHOICE_MAX_CHARS",
    "FIELD_COVER_KEYWORDS_TEMPLATE",
    "FIND_MAX_SECONDS",
    "FK_FOUND_COVER_TOPIC",
    "KEYWORD_MAX_CHARS",
    "KEYWORD_MIN_CHARS",
    "KEYWORD_SETS_MAX",
    "KIND_FOUND_DESIGNED",
    "KIND_FOUND_OWN",
    "KIND_FOUND_PHOTO",
    "LIBRARY_PAUSE_SECONDS",
    "LIBRARY_TRIES",
    "LOG_BLIND",
    "LOG_FOUND",
    "LOG_FOUND_COVER",
    "LOG_LIBRARY_SILENT",
    "LOG_MODEL_FAILED",
    "LOG_NOT_TAKEN",
    "LOG_SEARCH_LOST",
    "LOG_TAKEN",
    "PHOTOS_KEPT_MAX",
    "PHOTOS_LOOKED_AT_MAX",
    "PHOTOS_PER_SEARCH",
    "PHOTO_SWITCHES_MAX",
    "REASON_COVER_KEYWORDS_INVALID",
    "TABLE_FOUND_COVERS",
    "TEXT_COVER_CHOSEN",
    "TEXT_COVER_DESIGNED",
    "TEXT_COVER_PHOTO",
    "TEXT_COVER_SCREENSHOT",
    "TEXT_LICENCE_NOTE",
    "TEXT_RIGHTS_NOTE",
]
