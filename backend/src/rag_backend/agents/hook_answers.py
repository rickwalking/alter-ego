"""Reading the openings a model offers for slide 1, within the limits of a hook.

The page cannot save a hook over its limits, so a longer one is no choice. When too few
fit, the model is asked to shorten them; what fitted before is kept.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from itertools import count

from rag_backend.agents.llm_json_retry import AnswerRefusedError
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.constants.content_mode import (
    HOOK_MAX_WORDS,
    HOOK_TEXT_MAX_CHARS,
)

ERR_HOOKS_TOO_LONG = "hooks_too_long"
_ENOUGH = 3
_MOST_TURNS = 2
"""How often they go back while none fits; when a few fit, once."""
_DOMAIN, _VERSION = "carousel_hook", "v1"


def fits_a_hook(text: str) -> bool:
    """Whether ``text`` can be saved as the opening of a carousel."""
    return len(text) <= HOOK_TEXT_MAX_CHARS and len(text.split()) <= HOOK_MAX_WORDS


def _refusal(long: Sequence[str]) -> AnswerRefusedError:
    text, _model = render_prompt(
        _DOMAIN,
        "shorten",
        {
            "hooks": list(long),
            "max_words": HOOK_MAX_WORDS,
            "max_characters": HOOK_TEXT_MAX_CHARS,
        },
        version=_VERSION,
    )
    return AnswerRefusedError(ERR_HOOKS_TOO_LONG, text.strip())


def within_limits(parse: Callable[[str], list[str]]) -> Callable[[str], list[str]]:
    """``parse`` for one question to a model, giving only openings that fit."""
    kept: dict[str, None] = {}
    turns = count()

    def read(raw: str) -> list[str]:
        offered = parse(raw)
        kept.update(dict.fromkeys(filter(fits_a_hook, offered)))
        long = [each for each in offered if not fits_a_hook(each)]
        if long and len(kept) < _ENOUGH and next(turns) < (1 if kept else _MOST_TURNS):
            raise _refusal(long)
        return list(kept)

    return read


__all__ = ["ERR_HOOKS_TOO_LONG", "fits_a_hook", "within_limits"]
