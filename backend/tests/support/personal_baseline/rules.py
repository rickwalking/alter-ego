"""Resolved contracts, themes, image prompts and the source-prompt inventory."""

from __future__ import annotations

import importlib
import json
import pkgutil
from hashlib import sha256
from pathlib import Path

from rag_backend.agents import prompts
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.services.carousel.image_prompt_package import (
    ImagePromptPackageRequest,
    render_image_prompt_package,
)
from rag_backend.application.services.carousel.presentation_policy import (
    RUBRIC_AUDIENCE_CONTENT,
    canonical_policy_json,
    render_presentation_policy_context,
    render_quality_rubric,
)
from rag_backend.application.services.carousel.theme_resolver import resolve_theme
from rag_backend.application.services.carousel.types import SlideData
from rag_backend.domain import constants
from rag_backend.domain.constants import (
    BRAND_KEYWORDS,
    CAROUSEL_THEMES,
    SUPPORTED_IMAGE_COMBOS,
    THEME_CATEGORY_KEYWORDS,
)
from rag_backend.domain.constants.runtime_skills import (
    get_runtime_skills_filesystem_root,
)
from tests.support.personal_baseline.inputs import MODES, personal_project

SOURCES_FILE = "sources.json"
_PROMPT_SUFFIXES = {".md", ".yaml"}
_README = "README.md"
_INLINE_PROMPTS = (
    ("agents.persona_agent", "_ENFORCE_PROMPT_FALLBACK"),
    ("agents.persona_agent", "_EVALUATE_PROMPT_FALLBACK"),
    ("agents.quality_agent", "_EVALUATE_PROMPT_FALLBACK"),
    ("agents.quality_agent", "_IMPROVE_PROMPT_FALLBACK"),
    ("agents.quality_agent", "_EEAT_PROMPT_FALLBACK"),
    ("agents.subagents.constants", "RESEARCHER_PROMPT_HEADER"),
    ("application.services.carousel_refinement", "DESIGN_PROMPT_TEMPLATE"),
    ("application.services.carousel_refinement", "IMAGE_PROMPT_REWRITE_TEMPLATE"),
    (
        "application.services.carousel.editorial_workflow_generators",
        "DISTINCTNESS_REDRAFT_NOTE",
    ),
    (
        "application.services.carousel.editorial_workflow_generators",
        "PARSE_FAILURE_REDRAFT_NOTE",
    ),
    ("infrastructure.llm.json_utils", "JSON_REPAIR_PROMPT"),
)
_UNMATCHED_TOPICS = ("Xadrez no parque", "Jardim de inverno", "Pão caseiro")


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def policy_goldens() -> dict[str, str]:
    """Each mode's contract, sized to its deck, as data and as prompt text."""
    files: dict[str, str] = {}
    for mode in MODES:
        project = personal_project(mode)
        policy = brief_for_project(project).policy
        files[f"rules/policy.{mode}.json"] = _json({
            "contract": json.loads(canonical_policy_json(policy)),
            "artwork_slides": sorted(artwork_slide_numbers(project) or ()),
            "prompt_context": render_presentation_policy_context(policy).splitlines(),
            "rubric": render_quality_rubric(
                policy, RUBRIC_AUDIENCE_CONTENT
            ).splitlines(),
        })
    return files


def _theme_for(topic: str, theme: str = "auto") -> dict[str, str]:
    project = personal_project(MODES[0])
    project.topic, project.title, project.niche = topic, None, ""
    project.theme = theme
    return resolve_theme(project)


def theme_golden() -> dict[str, str]:
    """Which colors every keyword, chosen theme and unmatched topic resolves to."""
    words = {
        word
        for table in (BRAND_KEYWORDS, THEME_CATEGORY_KEYWORDS)
        for keywords in table.values()
        for word in keywords
    }
    return {
        "rules/themes.json": _json({
            "chosen": {key: _theme_for("x", key) for key in CAROUSEL_THEMES},
            "keyword": {word: _theme_for(word) for word in words},
            "unmatched": {topic: _theme_for(topic) for topic in _UNMATCHED_TOPICS},
        })
    }


def image_prompt_golden() -> dict[str, str]:
    """The rendered artwork prompt of every supported model and style."""
    rendered: dict[str, str] = {}
    for model, style in sorted(SUPPORTED_IMAGE_COMBOS):
        project = personal_project(MODES[0])
        project.image_model, project.image_style = model, style
        slide = SlideData(1, "intro", "h", "b", image_prompt="A desk with ten screens")
        package = render_image_prompt_package(
            ImagePromptPackageRequest(project=project, slide=slide)
        )
        rendered[f"{model}/{style}"] = package.rendered_prompt
    return {"rules/image_prompts.json": _json(rendered)}


def file_checksums(root: Path) -> dict[str, str]:
    """SHA-256 of every prompt or skill file under ``root`` (READMEs excluded)."""
    return {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.suffix in _PROMPT_SUFFIXES and path.name != _README
    }


def prompt_constants() -> dict[str, str]:
    """Prompt versions, ids and texts kept in ``domain.constants`` modules."""
    found: dict[str, str] = {}
    for info in pkgutil.iter_modules(constants.__path__):
        module = importlib.import_module(f"{constants.__name__}.{info.name}")
        found.update({
            f"{info.name}.{name}": value
            for name, value in vars(module).items()
            if "PROMPT" in name and isinstance(value, str)
        })
    return found


def inline_prompts() -> dict[str, str]:
    """Prompt text written in Python outside ``domain.constants``."""
    return {
        f"{module}.{name}": getattr(
            importlib.import_module(f"rag_backend.{module}"), name
        )
        for module, name in _INLINE_PROMPTS
    }


def source_golden() -> dict[str, str]:
    """Checksums of every prompt source, including those no golden renders."""
    return {
        SOURCES_FILE: _json({
            "prompts": file_checksums(Path(prompts.__file__).parent),
            "skills": file_checksums(get_runtime_skills_filesystem_root()),
            "constants": prompt_constants(),
            "inline": inline_prompts(),
        })
    }


def all_rules() -> dict[str, str]:
    """Every rule golden, keyed by file name."""
    return {
        **policy_goldens(),
        **theme_golden(),
        **image_prompt_golden(),
        **source_golden(),
    }


__all__ = [
    "SOURCES_FILE",
    "all_rules",
    "file_checksums",
    "image_prompt_golden",
    "policy_goldens",
    "source_golden",
    "theme_golden",
]
