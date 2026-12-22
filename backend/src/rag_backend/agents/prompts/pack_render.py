"""Render a carousel's prompt from the pack its business profile selects.

The ``legacy`` pack keeps the renderer its files were written for. Every other
pack is strict: its values are checked first, an unknown name in the template
raises, and text from outside goes through the ``data`` filter, which delimits it.
Values are never compiled as templates, so ``{{ }}`` inside one stays plain text.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

import yaml
from jinja2 import StrictUndefined, TemplateSyntaxError, UndefinedError
from jinja2.meta import find_undeclared_variables
from yaml import YAMLError

from rag_backend.agents.prompts.pack_errors import (
    PromptPackError,
    PromptVariablesError,
)
from rag_backend.agents.prompts.pack_manifest import (
    PackPrompt,
    PromptPack,
    load_pack,
    pack_names,
)
from rag_backend.agents.prompts.pack_outside_text import (
    DATA_FILTER,
    refused_constructs,
    undelimited_names,
)
from rag_backend.agents.prompts.pack_variables import VARIABLES, checked_variables
from rag_backend.agents.prompts.registry import (
    PROMPTS_DIR,
    prompt_environment,
    render_prompt,
)
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.prompt_scope import PromptScope, RenderedPrompt
from rag_backend.domain.slide_objects import object_choices

TEMPLATE_KEY = "template"
MODEL_KEY = "model"
_ERR_TEMPLATE = "strict prompt {} is not a valid template: {}"
_ERR_UNKNOWN_NAMES = "strict prompt {} uses unknown variables: {}"
_ERR_UNDELIMITED = "strict prompt {} prints outside text without data(): {}"
_INVISIBLE = "\u00ad\u180e\u034f\u115f\u1160\u200b-\u200f\u3164\ufe00-\ufe0f\uffa0\u202a-\u202e\u2060-\u206f\ufeff"
_ERR_REFUSED = "strict prompt {} uses tags the check cannot follow: {}"
_ERR_CAPABILITY = "strict prompt {} serves {}, which has no variables model"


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


_strict_env = prompt_environment().overlay(undefined=StrictUndefined)
_strict_env.filters = {**_strict_env.filters, DATA_FILTER: delimited}


def _file(prompt: PackPrompt) -> dict[str, object]:
    text = (PROMPTS_DIR / prompt.path).read_text(encoding="utf-8")
    return dict(yaml.safe_load(text))


def _render_strict(
    prompt: PackPrompt, values: Mapping[str, object]
) -> tuple[str, dict[str, object]]:
    checked = checked_variables(prompt.capability, values)
    config = _file(prompt)
    try:
        text = _strict_env.from_string(str(config[TEMPLATE_KEY])).render(**checked)
    except UndefinedError as exc:
        raise PromptVariablesError(prompt.path, (str(exc),)) from exc
    model = config.get(MODEL_KEY)
    return text, dict(model) if isinstance(model, dict) else {}


def render_scoped(
    scope: PromptScope, capability: PromptCapability, values: Mapping[str, object]
) -> RenderedPrompt:
    """The ``capability`` prompt of ``scope``; raises before any model is called."""
    pack = load_pack(scope.pack)
    prompt = pack.find(capability, scope.mode)
    text, model = (
        _render_strict(
            prompt, {**_voice(scope), **_objects(scope, capability), **values}
        )
        if pack.strict
        else render_prompt(
            prompt.domain, prompt.name, dict(values), version=prompt.version
        )
    )
    return RenderedPrompt(text, model, _trace(pack, prompt))


def _voice(scope: PromptScope) -> dict[str, object]:
    """What every prompt of the pack receives; the style only feeds the voice guide."""
    voice = scope.voice
    if voice is None:
        return {}
    return {
        "profile_name": voice.profile_name,
        "forbidden_phrases": voice.forbidden_phrases,
    }


def _objects(scope: PromptScope, capability: PromptCapability) -> dict[str, object]:
    """The object library, for the slide plan of a template that draws from it."""
    if capability != PromptCapability.OUTLINE or not scope.draws_objects:
        return {}
    return {"objects": object_choices()}


def _trace(pack: PromptPack, prompt: PackPrompt) -> dict[str, str]:
    """What identifies the prompt in a Langfuse generation."""
    return {
        "prompt_pack": pack.name,
        "prompt_pack_hash": pack.digest[:16],
        "prompt_file": prompt.path,
    }


def _check_strict(prompt: PackPrompt) -> None:
    model = VARIABLES.get(prompt.capability)
    if model is None:
        raise PromptPackError(_ERR_CAPABILITY.format(prompt.path, prompt.capability))
    try:
        source = str(_file(prompt)[TEMPLATE_KEY])
        _strict_env.from_string(source)
        tree = _strict_env.parse(source)
    except (KeyError, TypeError, ValueError, YAMLError, TemplateSyntaxError) as exc:
        raise PromptPackError(_ERR_TEMPLATE.format(prompt.path, exc)) from exc
    unknown = sorted(find_undeclared_variables(tree) - set(model.model_fields))
    if unknown:
        raise PromptPackError(
            _ERR_UNKNOWN_NAMES.format(prompt.path, ", ".join(unknown))
        )
    refused = refused_constructs(tree)
    if refused:
        raise PromptPackError(_ERR_REFUSED.format(prompt.path, ", ".join(refused)))
    bare = undelimited_names(tree, set(model.model_fields))
    if bare:
        raise PromptPackError(_ERR_UNDELIMITED.format(prompt.path, ", ".join(bare)))


def validate_prompt_packs() -> tuple[str, ...]:
    """Startup check of every shipped pack; returns their names."""
    names = pack_names()
    for name in names:
        pack = load_pack(name)
        for prompt in pack.prompts if pack.strict else ():
            _check_strict(prompt)
    return names


__all__ = [
    "delimited",
    "render_scoped",
    "validate_prompt_packs",
]
