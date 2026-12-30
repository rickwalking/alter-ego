"""Which profile a deployment serves and when startup refuses it.

Gherkin: tests/features/business_profile_registry.feature
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from rag_backend.bootstrap.startup_validation import (
    StartupValidationError,
    validate_deployed_profile,
)
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import (
    BusinessProfileError,
    BusinessProfileResolver,
    bootstrap,
    build_business_profile_resolver,
)
from rag_backend.modules.business_profile.application.resolver import DeploymentChoice
from rag_backend.modules.business_profile.domain.references import AvailableParts
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
    YamlBusinessProfileRepository,
)
from rag_backend.worker import main as worker_main
from tests.unit.modules.business_profile.profile_support import (
    INSURANCE_KEY,
    insurance_document,
    set_field,
    write_profile,
)

pytestmark = pytest.mark.unit

_ALL_PARTS = AvailableParts(
    modes=frozenset({"educational", "news_analysis", "curiosities"}),
    prompt_packs=frozenset({"business/v6"}),
    templates=frozenset({"etiqueta"}),
    slop_gates=frozenset({"blocking"}),
    compliance_gates=frozenset({"life_insurance/v1"}),
)


def _settings(
    key: str = "", *, environment: str = "production", drafts: bool = False
) -> Settings:
    return Settings(
        environment=environment,
        business_profile_key=key,
        business_profile_allow_draft=drafts,
    )


def _beta_resolver(directory: Path) -> BusinessProfileResolver:
    document = insurance_document()
    set_field(document, "status", "beta")
    write_profile(directory, document)
    return BusinessProfileResolver(
        repository=YamlBusinessProfileRepository(directory),
        choice=DeploymentChoice(key=INSURANCE_KEY),
    )


@pytest.fixture
def insurance_is_a_draft(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shipped profiles, with the insurance one still a draft."""
    directory = tmp_path / "profiles"
    shutil.copytree(PROFILES_DIR, directory)
    document = insurance_document()
    set_field(document, "status", "draft")
    write_profile(directory, document)
    repository = YamlBusinessProfileRepository(directory)
    monkeypatch.setattr(bootstrap, "_repository", lambda: repository)


@pytest.mark.parametrize("key", ["", "  "])
def test_unset_key_serves_pedro_in_production(key: str) -> None:
    settings = _settings(key)
    validate_deployed_profile(settings)
    assert build_business_profile_resolver(settings).deployed().key == "pedro"


# Scenario: A missing key means the personal profile
def test_row_without_a_key_is_personal_on_any_deployment() -> None:
    resolver = build_business_profile_resolver(_settings(INSURANCE_KEY))
    assert resolver.resolve(None).key == "pedro"
    assert resolver.resolve(INSURANCE_KEY).key == INSURANCE_KEY


# Scenario: An unknown key never becomes another profile
@pytest.mark.parametrize("environment", ["production", "development"])
def test_unknown_key_stops_startup(environment: str) -> None:
    settings = _settings("nobody", environment=environment)
    with pytest.raises(StartupValidationError, match="nobody: key"):
        validate_deployed_profile(settings)


@pytest.mark.parametrize("key", ["nobody", "", "../pedro"])
def test_unknown_stored_key_raises(key: str) -> None:
    with pytest.raises(BusinessProfileError):
        build_business_profile_resolver(_settings()).resolve(key)


# Scenario: An invalid profile stops startup
@pytest.mark.parametrize(
    ("part", "field"),
    [
        ("modes", "editorial.modes"),
        ("prompt_packs", "editorial.prompt_pack"),
        ("templates", "visual.template"),
        ("slop_gates", "gates.slop"),
        ("compliance_gates", "gates.compliance"),
    ],
)
def test_beta_profile_with_a_missing_part_is_refused(
    tmp_path: Path, part: str, field: str
) -> None:
    parts = AvailableParts(**{**vars(_ALL_PARTS), part: frozenset()})
    with pytest.raises(BusinessProfileError) as caught:
        _beta_resolver(tmp_path).validate(parts)
    assert (caught.value.source, caught.value.field) == (INSURANCE_KEY, field)


# Scenario: A color is missing
@pytest.mark.parametrize(
    ("group", "name"), [("palette", "goiaba"), ("shades", "ceu_fundo")]
)
def test_beta_profile_without_a_template_color_is_refused(
    tmp_path: Path, group: str, name: str
) -> None:
    document = insurance_document()
    set_field(document, "status", "beta")
    colors = document["visual"][group]
    set_field(
        document,
        f"visual.{group}",
        {key: value for key, value in colors.items() if key != name},
    )
    write_profile(tmp_path, document)
    resolver = BusinessProfileResolver(
        repository=YamlBusinessProfileRepository(tmp_path),
        choice=DeploymentChoice(key=INSURANCE_KEY),
    )
    with pytest.raises(BusinessProfileError, match=name) as caught:
        resolver.validate(_ALL_PARTS)
    assert caught.value.field == f"visual.{group}"


# Scenario: A profile without a disclaimer
def test_claim_rules_need_a_disclaimer(tmp_path: Path) -> None:
    document = insurance_document()
    set_field(document, "status", "beta")
    set_field(document, "gates.footer_disclaimer", None)
    write_profile(tmp_path, document)
    resolver = BusinessProfileResolver(
        repository=YamlBusinessProfileRepository(tmp_path),
        choice=DeploymentChoice(key=INSURANCE_KEY),
    )
    with pytest.raises(BusinessProfileError, match="disclaimer") as caught:
        resolver.validate(_ALL_PARTS)
    assert caught.value.field == "gates.footer_disclaimer"


def test_beta_profile_with_every_part_is_served(tmp_path: Path) -> None:
    assert _beta_resolver(tmp_path).validate(_ALL_PARTS).key == INSURANCE_KEY


# Scenario: The insurance profile is served without the draft switch
@pytest.mark.parametrize("environment", ["production", "development"])
def test_the_shipped_insurance_profile_is_not_a_draft(environment: str) -> None:
    settings = _settings(INSURANCE_KEY, environment=environment)
    profile = build_business_profile_resolver(settings).validate(AvailableParts())
    assert profile.key == INSURANCE_KEY
    assert profile.publication.enabled is False


# Scenario: Production never serves a draft
@pytest.mark.usefixtures("insurance_is_a_draft")
@pytest.mark.parametrize("drafts", [True, False])
def test_production_refuses_a_draft(drafts: bool) -> None:
    with pytest.raises(StartupValidationError, match="draft"):
        validate_deployed_profile(_settings(INSURANCE_KEY, drafts=drafts))


async def test_the_worker_refuses_a_wrong_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _settings("nobody", environment="development")
    settings.carousel_checkpoint_backend = "postgres"
    monkeypatch.setattr(worker_main, "get_settings", lambda: settings)
    with pytest.raises(StartupValidationError, match="nobody: key"):
        async with worker_main.create_pgqueuer():
            pytest.fail("the worker started")


@pytest.mark.usefixtures("insurance_is_a_draft")
def test_development_serves_a_draft_only_when_allowed() -> None:
    allowed = _settings(INSURANCE_KEY, environment="development", drafts=True)
    validate_deployed_profile(allowed)
    refused = _settings(INSURANCE_KEY, environment="development")
    with pytest.raises(StartupValidationError, match="draft"):
        validate_deployed_profile(refused)
