"""What the research found, as text for a writer who may state nothing else."""

from __future__ import annotations

from collections.abc import Iterator, Mapping

_POINTS, _SUMMARY = "key_points", "summary"


def _facts_of(finding: Mapping[str, object]) -> Iterator[str]:
    summary, points = finding.get(_SUMMARY), finding.get(_POINTS)
    if isinstance(summary, str):
        yield summary.strip()
    for each in points if isinstance(points, list) else []:
        if isinstance(each, str):
            yield each.strip()


def known_facts(findings: object) -> str:
    """Every summary and every point of the findings, each once and in order.

    The studio's own material has points and no summary.
    """
    found = (
        [each for each in findings if isinstance(each, Mapping)]
        if isinstance(findings, list)
        else []
    )
    facts = (fact for finding in found for fact in _facts_of(finding) if fact)
    return "\n".join(f"- {fact}" for fact in dict.fromkeys(facts))


__all__ = ["known_facts"]
