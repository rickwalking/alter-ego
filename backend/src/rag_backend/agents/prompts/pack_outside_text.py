"""Find text from outside that a strict template prints without delimiters.

Every value counts as outside text unless it is listed as written by the
application, so a new variable is refused until someone decides about it.
"""

from __future__ import annotations

from collections.abc import Iterator

from jinja2 import nodes

DATA_FILTER = "data"
_FROM_THE_APPLICATION = frozenset({
    "body_max_characters",
    "cta_goal",
    "heading_max_characters",
    "locale",
    "object_choice",
    "objects",
    "phase",
    "presentation_policy_context",
    "quality_rubric",
    "role",
    "roles",
    "slide_count",
    "slide_limits",
    "slide_index",
    "slide_number",
    "slide_type",
    "tone_conversational",
    "tone_formal",
    "tone_humorous",
    "voice_floor",
})


_REFUSED = (
    nodes.AssignBlock,
    nodes.CallBlock,
    nodes.Extends,
    nodes.FromImport,
    nodes.Import,
    nodes.Include,
    nodes.Macro,
    nodes.NSRef,
    nodes.With,
)


def _bare_names(node: nodes.Node) -> Iterator[str]:
    """The names a node reads, except those delimited or only tested."""
    if isinstance(node, nodes.Name):
        yield node.name
    skipped: nodes.Node | None = None
    if isinstance(node, nodes.Filter) and node.name == DATA_FILTER:
        skipped = node.node
    elif isinstance(node, nodes.CondExpr):
        skipped = node.test
    for child in node.iter_child_nodes():
        if child is not skipped:
            yield from _bare_names(child)


def _bindings(tree: nodes.Template) -> list[tuple[set[str], set[str]]]:
    """The names each loop and assignment sets, with the names it reads."""
    pairs = [(loop.target, loop.iter) for loop in tree.find_all(nodes.For)]
    pairs += [(item.target, item.node) for item in tree.find_all(nodes.Assign)]
    return [(set(_bare_names(to)), set(_bare_names(source))) for to, source in pairs]


def refused_constructs(tree: nodes.Template) -> list[str]:
    """The tags that rename or move text where the check cannot follow it."""
    found = {type(node).__name__ for node in tree.find_all(_REFUSED)}
    return sorted(found)


def undelimited_names(tree: nodes.Template, variables: set[str]) -> list[str]:
    """The outside values printed without the ``data`` filter, sorted."""
    outside = variables - _FROM_THE_APPLICATION
    bindings = _bindings(tree)
    for _ in bindings:
        outside |= {name for to, source in bindings if source & outside for name in to}
    printed = {
        name for output in tree.find_all(nodes.Output) for name in _bare_names(output)
    }
    return sorted(printed & outside)


__all__ = ["DATA_FILTER", "refused_constructs", "undelimited_names"]
