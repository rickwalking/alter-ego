"""Mark text from outside in a prompt, so it cannot pass for the prompt itself."""

from __future__ import annotations

import re

_INVISIBLE = "\u00ad\u180e\u034f\u115f\u1160\u200b-\u200f\u3164\ufe00-\ufe0f\uffa0\u202a-\u202e\u2060-\u206f\ufeff"


def delimited(value: object, tag: str) -> str:
    """``value`` between ``<tag>`` lines it cannot open or close itself.

    Characters that do not show, such as a zero-width space, do not hide a tag.
    """
    name = f"[{_INVISIBLE}]*".join(re.escape(letter) for letter in tag)
    inner = re.sub(
        rf"[<\uff1c\ufe64](?=[\s/\uff0f{_INVISIBLE}]*{name}(?!\w))",
        "&lt;",
        str(value),
        flags=re.IGNORECASE,
    )
    return f"<{tag}>\n{inner}\n</{tag}>"


__all__ = ["delimited"]
