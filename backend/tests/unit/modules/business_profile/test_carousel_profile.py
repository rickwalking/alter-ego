"""Stamping a carousel with its profile and reading it back.

Gherkin: tests/features/business_profile_snapshot.feature
"""

from __future__ import annotations

import ast
import copy
import json
from pathlib import Path

import pytest

import rag_backend
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.business_profile import (
    BusinessProfileError,
    ForeignProfileError,
    ModeNotOfferedError,
)
from rag_backend.modules.business_profile.application.carousel_profile import (
    CarouselProfiles,
)
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
    DeploymentChoice,
)
from rag_backend.modules.business_profile.infrastructure.yaml_repository import (
    PROFILES_DIR,
    YamlBusinessProfileRepository,
)
from tests.unit.modules.business_profile.profile_support import (
    INSURANCE_KEY,
    insurance_document,
    set_field,
    write_profile,
)

_SRC = Path(rag_backend.__file__).parent
_CREATE_CALL = "CarouselProject"
_STAMP_CALL = "stamp_deployed_profile"
_HYDRATION = Path("infrastructure/database/models/carousel.py")


def _profiles(key: str, directory: Path = PROFILES_DIR) -> CarouselProfiles:
    return CarouselProfiles(
        BusinessProfileResolver(
            repository=YamlBusinessProfileRepository(directory),
            choice=DeploymentChoice(key=key, drafts_allowed=True),
        )
    )


def _project(**fields: object) -> CarouselProject:
    return CarouselProject(topic="t", audience="a", niche="n", **fields)


def _stamped(key: str, **fields: object) -> CarouselProject:
    project = _project(**fields)
    _profiles(key).stamp(project)
    return project


# Scenario: A new carousel stores the deployment's profile
@pytest.mark.parametrize("mode", [None, "news_analysis", "pov", "pov_news"])
def test_personal_carousel_of_any_current_mode_is_stamped(mode: str | None) -> None:
    project = _stamped("pedro", content_mode=mode)

    assert project.business_profile_key == "pedro"
    assert project.business_profile_snapshot is not None
    assert set(project.business_profile_snapshot) == {"content_hash", "profile"}
    assert _profiles("pedro").read(project) == _profiles("pedro").resolver.deployed()


# Scenario: Resume uses the original profile
def test_a_later_profile_edit_does_not_reach_an_existing_carousel(
    tmp_path: Path,
) -> None:
    write_profile(tmp_path, insurance_document())
    project = _project(content_mode="news_analysis")
    _profiles(INSURANCE_KEY, tmp_path).stamp(project)

    edited = insurance_document()
    set_field(edited, "identity.creator_name", "Outro Nome")
    write_profile(tmp_path, edited)
    later = _profiles(INSURANCE_KEY, tmp_path)

    assert later.resolver.deployed().identity.creator_name == "Outro Nome"
    assert later.read(project).identity.creator_name == "Seguros de Vida"


# Scenario: Resume uses the original profile
def test_a_snapshot_survives_a_json_round_trip_with_reordered_keys() -> None:
    project = _stamped(INSURANCE_KEY)
    project.business_profile_snapshot = json.loads(
        json.dumps(project.business_profile_snapshot, sort_keys=True)
    )
    assert _profiles(INSURANCE_KEY).read(project).key == INSURANCE_KEY


# Scenario: Old carousels keep working
def test_a_carousel_without_a_key_is_personal_and_left_as_it_is() -> None:
    project = _project()
    assert _profiles("pedro").read(project).key == "pedro"
    assert project.business_profile_key is None
    assert project.business_profile_snapshot is None


# Scenario: Mode not offered by the profile
def test_a_mode_the_profile_does_not_offer_leaves_the_project_unstamped() -> None:
    project = _project(content_mode="pov")
    with pytest.raises(ModeNotOfferedError):
        _profiles(INSURANCE_KEY).stamp(project)
    assert project.business_profile_key is None


# Scenario: Another company's carousel is refused
@pytest.mark.parametrize(
    ("stored", "deployed"), [("pedro", INSURANCE_KEY), (INSURANCE_KEY, "pedro")]
)
def test_a_carousel_of_another_deployment_is_refused(
    stored: str, deployed: str
) -> None:
    with pytest.raises(ForeignProfileError):
        _profiles(deployed).read(_stamped(stored))


# Scenario: Another company's carousel is refused
def test_an_old_personal_carousel_is_refused_on_the_insurance_deployment() -> None:
    with pytest.raises(ForeignProfileError):
        _profiles(INSURANCE_KEY).read(_project())


# Scenario: A changed snapshot is refused
def test_an_edited_snapshot_is_refused() -> None:
    project = _stamped("pedro")
    snapshot = copy.deepcopy(project.business_profile_snapshot)
    assert snapshot is not None
    snapshot["profile"]["identity"]["handle"] = "someone.else"
    project.business_profile_snapshot = snapshot
    with pytest.raises(BusinessProfileError, match="content hash"):
        _profiles("pedro").read(project)


# Scenario: A changed snapshot is refused
def test_a_snapshot_of_another_profile_is_refused() -> None:
    project = _stamped("pedro")
    project.business_profile_snapshot = _stamped(
        INSURANCE_KEY
    ).business_profile_snapshot
    with pytest.raises(BusinessProfileError, match="disagree"):
        _profiles("pedro").read(project)


# Scenario: A changed snapshot is refused
def test_a_key_without_a_snapshot_is_refused() -> None:
    project = _project(business_profile_key="pedro")
    with pytest.raises(BusinessProfileError, match="no stored profile"):
        _profiles("pedro").read(project)


def _calls(source: str) -> set[str]:
    return {
        node.func.id
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }


def _unstamped(source: str) -> bool:
    calls = _calls(source)
    return _CREATE_CALL in calls and _STAMP_CALL not in calls


# Scenario: Every way to create a carousel stores the profile
def test_every_module_that_creates_a_carousel_stamps_it() -> None:
    creators = [
        path
        for path in _SRC.rglob("*.py")
        if _CREATE_CALL in _calls(path.read_text(encoding="utf-8"))
        and path.relative_to(_SRC) != _HYDRATION
    ]
    assert len(creators) == 3
    assert [p for p in creators if _unstamped(p.read_text(encoding="utf-8"))] == []


# Scenario: Every way to create a carousel stores the profile
def test_the_creation_check_catches_a_place_that_forgets_the_stamp() -> None:
    assert _unstamped("repo.create_project(CarouselProject(topic='t'))")
