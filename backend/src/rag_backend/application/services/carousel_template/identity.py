"""Who a carousel's slides speak for.

A carousel written as a persona keeps that persona's identity and shows nothing of the
studio's. Any other one has the identity of the profile stored on it, where a project's
own creator name, handle and avatar win over the profile's. A value nobody declares is
not drawn; nothing falls back to another profile. What a person wrote on the last slide
wins over all of them.
"""

from __future__ import annotations

import html
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace

from rag_backend.application.services.carousel_template.cta_copy import cta_copy
from rag_backend.domain.closing_line import CLOSING_LINE_KEY, own_closing_line
from rag_backend.domain.constants import SHARED_IMAGES_DIR_NAME
from rag_backend.domain.constants.carousel import LANGUAGE_EN, LANGUAGE_PT
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.author_identity import (
    author_identity,
    closing_sentence,
    with_byline,
    with_handle,
    with_other_byline,
)
from rag_backend.domain.models.slide_look import LOOK_KEY, Signature, SlideLook, look_of
from rag_backend.modules.business_profile import LocalizedCta, carousel_profile


@dataclass(frozen=True)
class SlideIdentity:
    """The author shown on the slides; ``cta`` are the studio's closing sentences."""

    name: str
    handle: str
    website: str | None
    avatar_src: str | None
    cta: LocalizedCta | None = None
    closing: Mapping[str, Mapping[str, str]] | None = None

    def cta_sentence(self, goal: str | None, language: str) -> str:
        """The last slide's sentence for ``goal``."""
        own = closing_sentence(self.closing or {}, goal, language)
        if not own and self.cta is not None:
            own = cta_copy(self.cta, goal, language)
        return with_handle(own, self.handle, (goal, language))


def handle_with_at(handle: str) -> str:
    """``name.ai`` → ``@name.ai``; an ``@`` already there is kept, and no handle too."""
    return handle if not handle or handle.startswith("@") else f"@{handle}"


def slide_identity(
    project: CarouselProject, signature: Signature | None = None
) -> SlideIdentity:
    """The identity of ``project``, with what a person signed it with."""
    signature = signature or project.signature
    own = _own_identity(project)
    if signature is None:
        return own
    photo = signature.photo_file
    return replace(
        own,
        name=own.name if signature.name is None else signature.name,
        handle=own.handle if signature.handle is None else signature.handle,
        website=own.website if signature.website is None else signature.website or None,
        avatar_src=own.avatar_src if photo is None else photo or None,
    )


def signed_names(identity: SlideIdentity) -> str:
    """The lines of the name and the handle, each with its leading line break."""
    lines = (
        ("closing-name", identity.name),
        ("closing-handle", handle_with_at(identity.handle)),
    )
    return "".join(
        f'\n      <div class="{name}">{html.escape(text, quote=True)}</div>'
        for name, text in lines
        if text
    )


def _own_identity(project: CarouselProject) -> SlideIdentity:
    persona = author_identity(project.author_identity)
    if persona is None:
        return _studio_identity(project)
    signed = SlideIdentity(
        name=project.creator_name or persona.name,
        handle=project.creator_handle or persona.handle,
        website=persona.website or None,
        avatar_src=project_avatar_src(project) or persona.photo,
        closing=persona.closing,
    )
    if not persona.owns_studio:
        return signed
    studio = _studio_identity(project)
    return replace(
        studio,
        name=signed.name or studio.name,
        handle=signed.handle or studio.handle,
        website=signed.website or studio.website,
        avatar_src=signed.avatar_src or studio.avatar_src,
        closing=signed.closing,
    )


def _studio_identity(project: CarouselProject) -> SlideIdentity:
    profile = carousel_profile(project)
    declared = profile.identity
    return SlideIdentity(
        name=project.creator_name or declared.creator_name,
        handle=project.creator_handle or declared.handle or "",
        website=declared.website,
        avatar_src=project_avatar_src(project) or _asset_src(declared.avatar_asset),
        cta=profile.editorial.cta,
    )


_Texts = Callable[[str, str], str]


def _byline_of(project: CarouselProject, signature: Signature | None) -> list[str]:
    own = slide_identity(project, signature or Signature())
    return [own.name, handle_with_at(own.handle), own.website or ""]


def signs_its_texts(project: CarouselProject) -> bool:
    """Whether a persona that is not the studio's own signs the caption and posts."""
    persona = author_identity(project.author_identity)
    return persona is not None and not persona.owns_studio


def with_texts(project: CarouselProject, change: _Texts) -> None:
    """Pass every written text of ``project``, with its language, through ``change``."""
    blog = project.blog_translations or {}
    project.blog_translations = {
        language: change(text, language) for language, text in blog.items()
    }
    project.blog_markdown = change(project.blog_markdown or "", LANGUAGE_PT)
    project.caption = change(project.caption or "", LANGUAGE_PT)
    if project.linkedin_post_pt:
        project.linkedin_post_pt = change(project.linkedin_post_pt, LANGUAGE_PT)
    if project.linkedin_post_en:
        project.linkedin_post_en = change(project.linkedin_post_en, LANGUAGE_EN)


def signed_otherwise(
    project: CarouselProject, before: Signature | None, after: Signature | None
) -> bool:
    """Sign the texts the way the last slide is signed now; True when that differs."""
    if not signs_its_texts(project):
        return False
    lines = _byline_of(project, before), _byline_of(project, after)
    if lines[0] == lines[1]:
        return False
    with_texts(project, lambda text, language: with_other_byline(text, lines, language))
    return True


def signed_copy(project: CarouselProject, text: str, language: str) -> str:
    """A caption, post or article signed by the persona that is not the studio's own."""
    if not signs_its_texts(project):
        return text
    return with_byline(text, _byline_of(project, project.signature), language)


def signature_in(looks: Sequence[SlideLook | None]) -> Signature | None:
    """The signature a person wrote on one of the slides."""
    return next((look.signature for look in looks if look and look.signature), None)


def closing_line(
    slide: Mapping[str, object], project: CarouselProject, language: str
) -> str:
    """What the last slide says: the line written for it, or its author's sentence."""
    own = own_closing_line(slide.get(CLOSING_LINE_KEY))
    signature = signature_in([_look(slide)])
    identity = slide_identity(project, signature)
    return own or identity.cta_sentence(project.cta_goal, language)


def _look(slide: Mapping[str, object]) -> SlideLook | None:
    look = slide.get(LOOK_KEY)
    return look if isinstance(look, SlideLook) else look_of(look)


def project_avatar_src(project: CarouselProject) -> str | None:
    """The project's own avatar; a staged managed asset wins over a legacy URL."""
    if project.creator_asset_id is not None and project.creator_asset_staged_path:
        return project.creator_asset_staged_path
    return project.creator_avatar_url or None


def _asset_src(asset: str | None) -> str | None:
    return f"{SHARED_IMAGES_DIR_NAME}/{asset}" if asset else None


__all__ = [
    "SlideIdentity",
    "closing_line",
    "handle_with_at",
    "project_avatar_src",
    "signature_in",
    "signed_copy",
    "signed_names",
    "signed_otherwise",
    "signs_its_texts",
    "slide_identity",
    "with_texts",
]
