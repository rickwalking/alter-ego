"""Loading and refusing profile files.

Gherkin: tests/features/business_profile_registry.feature
"""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_backend.domain.constants.blog_generation import BLOG_DEFAULT_PERSONA_NAME
from rag_backend.domain.constants.content_mode import (
    CONTENT_MODE_EDUCATIONAL,
    CONTENT_MODES,
    DEFAULT_CONTENT_MODE,
)
from rag_backend.modules.business_profile import BusinessProfileError
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
    YamlBusinessProfileRepository,
    load_profile,
)
from tests.unit.modules.business_profile.profile_support import (
    INSURANCE_KEY,
    insurance_document,
    set_field,
    write_profile,
)

pytestmark = pytest.mark.unit


# Scenario: The personal profile equals today's constants
def test_pedro_equals_the_constants_in_the_code() -> None:
    profile = load_profile(PROFILES_DIR / "pedro.yaml")
    identity = profile.identity
    assert identity.creator_name == "Pedro Marins"
    assert identity.website == "marinssolutions.com"
    assert identity.handle == "pedromarins.ai"
    assert identity.avatar_asset == "about-pedro.jpg"
    assert identity.persona_name == BLOG_DEFAULT_PERSONA_NAME == "Pedro"
    assert profile.editorial.cta.pt.model_dump() == {
        "follow": "Siga {handle}: eu traduzo IA em decisões reais.",
        "send": "Manda pra quem precisa ouvir isso.",
        "comment": "Discorda? Me diz nos comentários.",
    }
    assert profile.editorial.cta.en.model_dump() == {
        "follow": "Follow {handle}: I turn AI into real decisions.",
        "send": "Send this to someone who needs to hear it.",
        "comment": "Disagree? Tell me in the comments.",
    }
    assert set(profile.editorial.modes) == CONTENT_MODES - {CONTENT_MODE_EDUCATIONAL}
    assert profile.editorial.default_mode == DEFAULT_CONTENT_MODE


def test_insurance_declares_no_borrowed_identity() -> None:
    profile = YamlBusinessProfileRepository().get(INSURANCE_KEY)
    assert profile.identity.website is None
    assert profile.publication.enabled is False
    assert "marins" not in profile.model_dump_json().lower()


# Scenario: A profile file with a bad field is refused
@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("surprise", "x"),
        ("identity.nickname", "x"),
        ("visual.palette.mata", "green"),
        ("visual.palette.mata", "#12332"),
        ("identity.website", "https://example.com"),
        ("identity.handle", "@someone"),
        ("identity.avatar_asset", "../secret.png"),
        ("sources.allowed_domains", ["not a host"]),
        ("persona.tone_attributes.formal", 1.4),
        ("status", "published"),
        ("schema_version", 2),
        ("editorial.cta.pt.follow", "Siga {name}"),
        ("editorial.modes", []),
    ],
)
def test_bad_field_is_named(tmp_path: Path, path: str, value: object) -> None:
    document = insurance_document()
    set_field(document, path, value)
    with pytest.raises(BusinessProfileError) as caught:
        load_profile(write_profile(tmp_path, document))
    assert caught.value.field.startswith(path)
    assert caught.value.source == f"{INSURANCE_KEY}.yaml"


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/a",
        "https:///nohost",
        "https://someone@example.com/a",
        "ftp://example.com",
    ],
)
def test_bad_source_url_is_named(tmp_path: Path, url: str) -> None:
    document = insurance_document()
    set_field(document, "sources.seed", [{"title": "Lei", "url": url}])
    with pytest.raises(BusinessProfileError) as caught:
        load_profile(write_profile(tmp_path, document))
    assert caught.value.field == "sources.seed.0.url"


def test_missing_required_field_is_named(tmp_path: Path) -> None:
    document = insurance_document()
    del document["identity"]["creator_name"]
    with pytest.raises(BusinessProfileError) as caught:
        load_profile(write_profile(tmp_path, document))
    assert caught.value.field == "identity.creator_name"


def test_default_mode_must_be_offered(tmp_path: Path) -> None:
    document = insurance_document()
    set_field(document, "editorial.default_mode", "pov")
    with pytest.raises(BusinessProfileError, match="default_mode must be one of"):
        load_profile(write_profile(tmp_path, document))


def test_key_must_match_the_file_name(tmp_path: Path) -> None:
    path = write_profile(tmp_path, insurance_document())
    renamed = path.rename(tmp_path / "other.yaml")
    with pytest.raises(BusinessProfileError, match=r"other\.yaml: key: must equal"):
        load_profile(renamed)


@pytest.mark.parametrize("text", ["- a\n- b\n", "key: [unclosed", ""])
def test_a_file_that_is_not_a_mapping_is_refused(tmp_path: Path, text: str) -> None:
    path = tmp_path / "broken.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BusinessProfileError, match="not a valid YAML mapping"):
        load_profile(path)


# Scenario: A profile file with a credential is refused
@pytest.mark.parametrize(
    "secret",
    [
        "sk-" + "a1B2" * 6,
        "EAA" + "Zx9" * 8,
        "123456789:" + "Ab1_" * 9,
        "Bearer " + "abc123" * 4,
        "eyJhbGciOiJIUzI1NiJ9.payload",
        "0123456789abcdef" * 4,
        "postgresql://user:hunter2@db.example.com/app",
        "-----BEGIN RSA PRIVATE KEY-----",
    ],
)
def test_credential_is_refused_and_not_repeated(tmp_path: Path, secret: str) -> None:
    document = insurance_document()
    set_field(document, "editorial.topics", ["carência", secret])
    with pytest.raises(BusinessProfileError, match="credential") as caught:
        load_profile(write_profile(tmp_path, document))
    assert caught.value.field == "editorial.topics.1"
    assert secret not in str(caught.value)


def test_an_invalid_value_is_not_repeated(tmp_path: Path) -> None:
    document = insurance_document()
    set_field(document, "identity.handle", "Not A Handle")
    with pytest.raises(BusinessProfileError) as caught:
        load_profile(write_profile(tmp_path, document))
    assert "Not A Handle" not in str(caught.value)


@pytest.mark.parametrize(("length", "accepted"), [(500, True), (501, False)])
def test_an_audience_fits_the_create_request(
    tmp_path: Path, length: int, accepted: bool
) -> None:
    document = insurance_document()
    audience = ("conta " * 84)[: length - 1] + "."
    set_field(document, "editorial.audience", audience)
    path = write_profile(tmp_path, document)
    if accepted:
        assert load_profile(path).editorial.audience == audience
        return
    with pytest.raises(BusinessProfileError) as caught:
        load_profile(path)
    assert caught.value.field == "editorial.audience"
