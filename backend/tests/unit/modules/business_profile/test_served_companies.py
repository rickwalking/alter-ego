"""The companies the personal deployment serves besides its own.

Gherkin: tests/features/dashboard_tenants_ae0685.feature
"""

from __future__ import annotations

import shutil
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
import yaml

from rag_backend.api.dependencies.agents import (
    AccessContext,
    _assert_carousel_project_access,
)
from rag_backend.application.services.carousel import claims_policy
from rag_backend.application.services.carousel.image_artwork import (
    artwork_slide_numbers,
)
from rag_backend.application.tools.carousel.access import (
    CarouselToolAccessContext,
    load_authorized_project,
    verify_carousel_workflow_start_access,
)
from rag_backend.bootstrap.startup_validation import (
    StartupValidationError,
    validate_deployed_profile,
)
from rag_backend.domain.constants.access_control import (
    ERR_CAROUSEL_TOOL_ACCESS_DENIED,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.config.settings import Settings
from rag_backend.modules.business_profile import (
    CompanyChoiceError,
    ForeignProfileError,
    NotInCompanyError,
    PublicationRefusedError,
    bootstrap,
    carousel_profile,
    checked_choice,
    chosen_profile,
    company_chosen,
    deployed_profile,
    ensure_profile_can_publish,
    may_name_own_rubric,
    may_publish,
    persona_name_fits,
    refuse_tenant_carousel,
    stamp_chosen_profile,
    stamp_deployed_profile,
    starting_rubric,
)
from rag_backend.modules.business_profile.infrastructure.starter_kit_files import (
    STARTER_KITS_DIR,
)
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
    YamlBusinessProfileRepository,
)
from rag_backend.modules.editorial.infrastructure.deployed_profile_guard import (
    ensure_deployed_profile,
)
from tests.support.insurance_deployment import INSURANCE_KEY
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.unit.modules.business_profile.profile_support import (
    insurance_document,
    set_field,
    write_profile,
)

pytestmark = pytest.mark.unit

_OWN_NAMES = {
    "key",
    "display_name",
    "identity.persona_name",
    "identity.creator_name",
    "identity.handle",
}
_OWN_KIT = {"profile_key", "persona_description", "rubric.name"}


def _settings(tenants: str, key: str = "", environment: str = "production") -> Settings:
    return Settings(
        environment=environment,
        business_profile_key=key,
        business_profile_tenants=tenants,
    )


def _project(mode: str = "news_analysis") -> CarouselProject:
    return CarouselProject(topic="t", audience="a", niche="n", content_mode=mode)


def _company_project() -> CarouselProject:
    project = _project("educational")
    with company_chosen(TEST_COMPANY):
        stamp_chosen_profile(project)
    return project


def _ship(monkeypatch: pytest.MonkeyPatch, directory: Path) -> None:
    repository = YamlBusinessProfileRepository(directory)
    monkeypatch.setattr(bootstrap, "_repository", lambda: repository)


# Scenario: No companies listed
@pytest.mark.parametrize("listed", ["", " ", ","])
def test_an_empty_list_serves_the_personal_profile_only(listed: str) -> None:
    validate_deployed_profile(_settings(listed))
    resolver = bootstrap.build_business_profile_resolver(_settings(listed))
    assert resolver.choice.tenants == ()
    assert not resolver.choice.serves(TEST_COMPANY)


# Scenario: Choosing a company
def test_production_starts_with_the_test_company() -> None:
    validate_deployed_profile(_settings(f" {TEST_COMPANY} ,{INSURANCE_KEY}"))


# Scenario: A wrong list stops startup
@pytest.mark.parametrize(
    ("listed", "named"),
    [
        ("nobody", "nobody"),
        ("pedro", "pedro"),
        (f"{TEST_COMPANY},{TEST_COMPANY}", TEST_COMPANY),
    ],
)
def test_a_wrong_list_stops_startup(listed: str, named: str) -> None:
    with pytest.raises(StartupValidationError, match=named):
        validate_deployed_profile(_settings(listed))


# Scenario: A wrong list stops startup
def test_a_draft_company_stops_production(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    directory = tmp_path / "profiles"
    shutil.copytree(PROFILES_DIR, directory)
    document = insurance_document()
    set_field(document, "status", "draft")
    write_profile(directory, document)
    _ship(monkeypatch, directory)
    with pytest.raises(StartupValidationError, match=INSURANCE_KEY):
        validate_deployed_profile(_settings(INSURANCE_KEY))


# Scenario: A wrong list stops startup
def test_two_companies_with_one_persona_name_stop_startup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    directory = tmp_path / "profiles"
    shutil.copytree(PROFILES_DIR, directory)
    document = insurance_document()
    set_field(document, "identity.persona_name", "Seguros (teste)")
    write_profile(directory, document)
    _ship(monkeypatch, directory)
    with pytest.raises(StartupValidationError, match="persona_name"):
        validate_deployed_profile(_settings(f"{TEST_COMPANY},{INSURANCE_KEY}"))


# Scenario: A company installation lists companies
def test_a_company_deployment_with_a_list_does_not_start() -> None:
    with pytest.raises(StartupValidationError, match="tenants"):
        validate_deployed_profile(_settings(TEST_COMPANY, key=INSURANCE_KEY))


# Scenario: Choosing a company
def test_the_choice_decides_a_new_carousel(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)
    project = _company_project()
    assert project.business_profile_key == TEST_COMPANY
    assert chosen_profile().key == "pedro"


# Scenario: A choice that is not served
def test_only_served_companies_can_be_chosen(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)
    assert checked_choice(TEST_COMPANY) == TEST_COMPANY
    assert checked_choice("pedro") is None
    for key in (INSURANCE_KEY, "nobody", "", "../pedro"):
        with pytest.raises(CompanyChoiceError):
            checked_choice(key)


# Scenario: A carousel of another company
def test_a_stored_carousel_ignores_the_choice(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_companies(monkeypatch)
    company, personal = _company_project(), _project()
    stamp_deployed_profile(personal)
    assert carousel_profile(company).key == TEST_COMPANY
    with company_chosen(TEST_COMPANY):
        assert carousel_profile(personal).key == "pedro"
        assert deployed_profile().key == "pedro"


# Scenario: No companies listed
def test_a_company_carousel_is_foreign_without_the_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    project = _company_project()
    serve_companies(monkeypatch, "")
    with pytest.raises(ForeignProfileError):
        carousel_profile(project)


# Scenario: Publishing for a listed company
def test_a_listed_company_never_publishes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    directory = tmp_path / "profiles"
    shutil.copytree(PROFILES_DIR, directory)
    path = directory / f"{TEST_COMPANY}.yaml"
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    set_field(document, "publication.enabled", value=True)
    write_profile(directory, document)
    _ship(monkeypatch, directory)
    serve_companies(monkeypatch)
    project = _company_project()
    assert carousel_profile(project).publication.enabled
    for key in (None, TEST_COMPANY):
        with company_chosen(key):
            assert not may_publish(project)
            with pytest.raises(PublicationRefusedError):
                ensure_profile_can_publish(project)


# Scenario: The owner's data in a company
def test_the_owners_material_is_refused_for_a_company_carousel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    refuse_tenant_carousel(_project())
    with pytest.raises(NotInCompanyError):
        refuse_tenant_carousel(_company_project())


# Scenario: The owner's chat and a company's carousel
async def test_a_chat_tool_refuses_a_company_carousel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    project, own = _company_project(), _project()
    project.owner_id = own.owner_id = "u"
    access = CarouselToolAccessContext(owner_user_id="u")
    repo = MagicMock()
    repo.get_project_by_id = AsyncMock(return_value=project)
    answer = await load_authorized_project(str(project.id), repo, access)
    assert answer == NotInCompanyError.code
    context = AccessContext(
        tool_access=access, verify_access=verify_carousel_workflow_start_access
    )
    with pytest.raises(ValueError, match=ERR_CAROUSEL_TOOL_ACCESS_DENIED):
        await _assert_carousel_project_access(str(project.id), repo, access=context)
    repo.get_project_by_id = AsyncMock(return_value=own)
    await _assert_carousel_project_access(str(own.id), repo, access=context)


# Scenario: The company's persona and rubric stay out of the owner's
def test_names_tell_whose_persona_and_rubric_it_is(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    with company_chosen(TEST_COMPANY):
        company = chosen_profile()
    persona, rubric = company.identity.persona_name, starting_rubric(company)
    assert rubric is not None
    assert persona_name_fits(persona.upper(), TEST_COMPANY)
    assert not persona_name_fits(persona, "pedro")
    assert persona_name_fits("Pedro Marins", "pedro")
    assert not persona_name_fits("Pedro Marins", TEST_COMPANY)
    assert not may_name_own_rubric(f" {rubric.name.upper()} ")
    assert not may_name_own_rubric("Studio C-anything")
    assert may_name_own_rubric("Pedro Marins")


def _flat(document: object, prefix: str = "") -> dict[str, object]:
    if not isinstance(document, dict):
        return {prefix: document}
    found: dict[str, object] = {}
    for name, value in document.items():
        found |= _flat(value, f"{prefix}.{name}" if prefix else str(name))
    return found


def _changed(directory: Path) -> set[str]:
    one, other = (
        _flat(yaml.safe_load((directory / f"{key}.yaml").read_text(encoding="utf-8")))
        for key in (INSURANCE_KEY, TEST_COMPANY)
    )
    assert one.keys() == other.keys()
    return {name for name, value in one.items() if other[name] != value}


# Scenario: The test company differs from the insurance one in its name only
def test_the_test_company_follows_the_insurance_rules() -> None:
    assert _changed(PROFILES_DIR) == _OWN_NAMES
    assert _changed(STARTER_KITS_DIR) == _OWN_KIT


# Scenario: The test company differs from the insurance one in its name only
def test_the_test_company_claims_nothing() -> None:
    profile = YamlBusinessProfileRepository(PROFILES_DIR).get(TEST_COMPANY)
    kit = (STARTER_KITS_DIR / f"{TEST_COMPANY}.yaml").read_text(encoding="utf-8")
    assert "teste" in profile.display_name
    assert profile.identity.broker_registration is None
    assert not profile.publication.enabled
    assert yaml.safe_load(kit)["approval"] is None


def _worker_session(project: CarouselProject) -> MagicMock:
    return MagicMock(get=AsyncMock(return_value=project))


# Scenario: The worker has no choice
@pytest.mark.asyncio
async def test_the_worker_follows_the_company_stored_in_the_carousel(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    project = _company_project()
    await ensure_deployed_profile(_worker_session(project), "p1")
    assert chosen_profile().key == deployed_profile().key != TEST_COMPANY
    monkeypatch.setattr(
        claims_policy, "load_carousel_project", AsyncMock(return_value=project)
    )
    policy = await claims_policy.start_claims_policy(_worker_session(project), "p1")
    assert policy.profile is not None
    assert policy.profile.key == TEST_COMPANY
    assert policy.state_fields()
    assert artwork_slide_numbers(project) == frozenset()


# Scenario: The worker has no choice
@pytest.mark.asyncio
async def test_the_worker_refuses_a_company_no_longer_listed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_companies(monkeypatch)
    project = _company_project()
    serve_companies(monkeypatch, "")
    with pytest.raises(ForeignProfileError):
        await ensure_deployed_profile(_worker_session(project), "p1")
