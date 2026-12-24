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
    ForeignProfileError,
    ModeNotOfferedError,
    UnusableSnapshotError,
)
from rag_backend.modules.business_profile.application.carousel_profile import (
    CarouselProfiles,
)
from rag_backend.modules.business_profile.application.resolver import (
    BusinessProfileResolver,
    DeploymentChoice,
)
from rag_backend.modules.business_profile.domain.snapshot import content_hash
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
_STAMP_CALLS = ("stamp_deployed_profile", "stamp_chosen_profile")
_HYDRATION = Path("infrastructure/database/models/carousel.py")
_E2E_SEED = Path(__file__).parents[4] / "scripts" / "seed_e2e_carousel_fixtures.py"
_STORED = Path(__file__).parents[3] / "fixtures" / "business_profile_snapshots"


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


def _refusal(project: CarouselProject) -> str:
    """Why the personal deployment refuses the stored profile."""
    with pytest.raises(UnusableSnapshotError) as caught:
        _profiles("pedro").read(project)
    assert caught.value.code == "carousel_profile_snapshot_unusable"
    return caught.value.reason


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
    assert "content hash" in _refusal(project)


# Scenario: A changed snapshot is refused
def test_a_snapshot_of_another_profile_is_refused() -> None:
    project = _stamped("pedro")
    project.business_profile_snapshot = _stamped(
        INSURANCE_KEY
    ).business_profile_snapshot
    assert "disagree" in _refusal(project)


# Scenario: A changed snapshot is refused
def test_a_key_without_a_snapshot_is_refused() -> None:
    project = _project(business_profile_key="pedro")
    assert "no stored profile" in _refusal(project)


# Scenario: A stored profile this release cannot read is refused
def test_an_unreadable_snapshot_is_refused_with_a_stable_code() -> None:
    project = _stamped("pedro")
    snapshot = copy.deepcopy(project.business_profile_snapshot)
    assert snapshot is not None
    del snapshot["profile"]["identity"]
    snapshot["content_hash"] = content_hash(snapshot["profile"])
    project.business_profile_snapshot = snapshot
    assert "cannot read" in _refusal(project)


# Scenario: A profile stored by an earlier release still reads
@pytest.mark.parametrize("key", ["pedro", INSURANCE_KEY])
def test_a_profile_stored_by_the_first_release_still_reads(key: str) -> None:
    stored = json.loads((_STORED / f"{key}.v1.json").read_text(encoding="utf-8"))
    project = _project(business_profile_key=key, business_profile_snapshot=stored)
    assert _profiles(key).read(project).key == key


def _named_calls(function: ast.AST, name: str) -> int:
    return sum(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
        for node in ast.walk(function)
    )


def _creations(source: str) -> list[tuple[int, int]]:
    """Each top-level definition that creates carousels: (created, stamped)."""
    counts = [
        (
            _named_calls(node, _CREATE_CALL),
            sum(_named_calls(node, name) for name in _STAMP_CALLS),
        )
        for node in ast.parse(source).body
    ]
    return [pair for pair in counts if pair[0]]


# Scenario: Every way to create a carousel stores the profile
def test_every_creation_of_a_carousel_is_stamped() -> None:
    creations = [
        pair
        for path in [*_SRC.rglob("*.py"), _E2E_SEED]
        if path != _SRC / _HYDRATION
        for pair in _creations(path.read_text(encoding="utf-8"))
    ]
    assert len(creations) == 4
    assert all(created == stamped for created, stamped in creations)


# Scenario: Every way to create a carousel stores the profile
def test_the_creation_check_catches_a_second_unstamped_creation() -> None:
    source = (
        "def make():\n"
        "    first = CarouselProject(topic='t')\n"
        "    stamp_deployed_profile(first)\n"
        "    return CarouselProject(topic='u')\n"
    )
    assert _creations(source) == [(2, 1)]
