"""What the writer of a slide knows about the studio it writes for.

Gherkin: tests/features/slide_reword_ae0709.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest

from rag_backend.api.dependencies import slide_reword
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE
from rag_backend.modules.slide_editor.public import ModelWriter
from tests.unit.llm_fakes_ae0391 import FakeChat

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("persona", [None, PersonaProfile(name="Ana Prado")])
async def test_a_personal_carousel_is_written_as_its_persona(
    monkeypatch: pytest.MonkeyPatch, persona: PersonaProfile | None
) -> None:
    fast = FakeChat()
    container = Mock()
    container.fast_llm_service.return_value.chat_model = fast
    acl = Mock()
    acl.return_value.project_persona = AsyncMock(return_value=persona)
    monkeypatch.setattr(slide_reword, "get_container", lambda: container)
    monkeypatch.setattr(slide_reword, "PovInputsAcl", acl)
    monkeypatch.setattr(slide_reword, "load_content_mode_brief", AsyncMock())
    monkeypatch.setattr(slide_reword, "prompts_of", lambda _brief: LEGACY_SCOPE)

    writer = await slide_reword.slide_writer(AsyncMock(), "p", "u")
    assert isinstance(writer, ModelWriter)
    assert writer.model is fast
    assert (writer.brief.project_id, writer.brief.user_id) == ("p", "u")
    assert ("Ana Prado" in writer.brief.voice) is (persona is not None)
    assert bool(writer.brief.voice) is (persona is not None)
