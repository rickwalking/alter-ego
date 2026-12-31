"""The valley itself: one long picture, of which each slide shows its own stretch.

The hills are curves through heights written down once for the longest carousel, so
that they go on over the edge between two slides, however many there are.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rag_backend.application.services.carousel_template.families.kit import (
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    FamilySlide,
)
from rag_backend.application.services.carousel_template.families.scenery.choice import (
    Scene,
    scene_of,
)
from rag_backend.application.services.carousel_template.families.scenery.pieces import (
    Far,
    Stand,
    drawn,
    placed,
)
from rag_backend.application.services.carousel_template.families.scenery.sky import (
    Air,
    Busy,
    disc,
    rain,
    stars,
    wind,
)

FOOT = 1296
"""Where the buildings stand; the strip with a source begins there."""

_STEP = 270
_BACK = (
    *(852, 806, 818, 846, 812, 786, 842, 880, 834, 800, 812, 866),
    *(838, 794, 832, 872, 826, 804, 858, 836, 798, 826, 878, 842),
    *(806, 846, 872, 818, 796, 838, 866, 824, 802, 850, 880, 832),
    *(800, 828, 868, 840, 806, 822, 850, 820),
)
_FRONT = (
    *(1078, 1010, 990, 1052, 1026, 976, 1030, 1066, 1012, 982, 1040, 1072),
    *(1022, 980, 1018, 1070, 1034, 988, 1008, 1062, 1046, 984, 1016, 1074),
    *(1030, 978, 1024, 1068, 1006, 986, 1048, 1070, 1018, 980, 1036, 1064),
    *(1004, 992, 1056, 1040, 984, 1020, 1060, 1010),
)
_GROUND = (1290, 1272, 1284, 1262, 1278, 1290, 1266, 1282, 1270, 1288, 1264)
"""The heights of the two hills and of the street, every 270 pixels."""

_FAR_TURNS = (Far.HOUSE, Far.TREES, Far.TALL_HOUSE, Far.LONG_HOUSE, Far.TOWER)
_FAR_PLACES = (110, 420, 660, 880)
_FAR_CLEAR = 20
_LEAST_SUN = 60
_DEEP_TURN = 2
"""Which of every three slides has the lighter one of the two dark skies."""


def _height(heights: Sequence[int], at: int) -> int:
    return heights[at % len(heights)]


def ridge_at(heights: Sequence[int], x: float) -> float:
    """How high the hill is at ``x`` of the long picture."""
    at = int(x // _STEP)
    share = x / _STEP - at
    before, one, two, after = (_height(heights, at + by) for by in (-1, 0, 1, 2))
    first, last = (two - before) / 2, (after - one) / 2
    square, cube = share**2, share**3
    return (
        (2 * cube - 3 * square + 1) * one
        + (cube - 2 * square + share) * first
        + (3 * square - 2 * cube) * two
        + (cube - square) * last
    )


def _ridge(heights: Sequence[int], start: int, name: str) -> str:
    """The hill between the edges of the slide that begins at ``start``."""
    first = start // _STEP
    path = f"M0 {_height(heights, first)}"
    for step in range(SLIDE_WIDTH // _STEP):
        x, at = step * _STEP, first + step
        before, one, two, after = (_height(heights, at + by) for by in (-1, 0, 1, 2))
        path += (
            f"C{x + _STEP / 3:.0f} {one + (two - before) / 6:.0f} "
            f"{x + 2 * _STEP / 3:.0f} {two - (after - one) / 6:.0f} {x + _STEP} {two}"
        )
    return f'<path class="{name}" d="{path}V{SLIDE_HEIGHT}H0Z"/>'


@dataclass(frozen=True)
class View:
    """The stretch of the valley on one slide, with its texts down to ``free``.

    ``sky`` is the class of its colour: loud at dusk and at dawn, dark between them.
    ``busy`` is where something large stands, so that nothing small is half behind it.
    """

    slide: FamilySlide
    free: float
    sky: str
    busy: tuple[Busy, ...] = ()

    @property
    def start(self) -> int:
        """Where the slide begins in the long picture."""
        return (self.slide.number - 1) * SLIDE_WIDTH

    @property
    def scene(self) -> Scene:
        """What the texts of the carousel ask for."""
        return scene_of(self.slide.subjects, self.slide.number)

    @property
    def lights(self) -> float:
        """The share of the windows that are lit: none at first, all at the end."""
        return (self.slide.number - 1) / max(1, self.slide.total - 1)

    def _far(self) -> str:
        """Houses on the farthest hill that can be seen, where no text is."""
        heights = _FRONT if self.sky == "deep" else _BACK
        shown = ""
        for turn, left in enumerate(_FAR_PLACES):
            piece = _FAR_TURNS[(self.slide.number * 2 + turn) % len(_FAR_TURNS)]
            found = drawn(piece)
            foot = ridge_at(heights, self.start + left + found.width / 2) + 16
            is_hidden = any(
                left < each.right and left + found.width > each.left
                for each in self.busy
            )
            if not is_hidden and foot - found.height > self.free + _FAR_CLEAR:
                lights = round(self.lights + 0.2)
                shown += placed(piece, Stand(left, foot, 1, lights, "--pale"))
        roof = "deep" if self.sky == "night" else "night"
        return f'<g style="--roof:var(--{roof})">{shown}</g>' if shown else ""

    def _air(self) -> str:
        """The weather, or a clear sky; nothing of it over a text."""
        weather = self.scene.weather
        open_sky = Air(self.start, self.free + 24, FOOT - 60)
        shown = rain(open_sky, self.busy) if weather.rain else ""
        if weather.wind:
            shown += wind(Air(self.start, self.free + 20, FOOT - 420))
        if self.sky != "sun" and not weather.rain:
            shown += stars(Air(self.start, self.free + 24, 740), self.busy)
        return shown

    def _sun(self) -> str:
        """The sun low over the hill, where the sky under the texts has room."""
        radius = min(150.0, (790 - self.free) / 1.7)
        if self.sky != "sun" or self.scene.weather.rain or radius < _LEAST_SUN:
            return ""
        x = 850 if self.slide.number == 1 else 250
        return disc(x, 812 - radius * 0.62, radius)

    def drawn(self) -> str:
        """Sky, hills and weather, behind everything else."""
        wet = self.scene.weather.rain
        return (
            f'<path class="{self.sky}" d="M0 0H{SLIDE_WIDTH}V{SLIDE_HEIGHT}H0Z"/>'
            + self._sun()
            + ("" if wet else self._air())
            + _ridge(_BACK, self.start, "deep")
            + ("" if self.sky == "deep" else self._far())
            + _ridge(_FRONT, self.start, "night")
            + (self._far() if self.sky == "deep" else "")
            + (self._air() if wet else "")
        )


def sky_of(slide: FamilySlide) -> str:
    """The colour of the sky: dusk, a dark that changes, and dawn on the last slide."""
    if slide.number in {1, slide.total}:
        return "sun"
    return "deep" if slide.number % 3 == _DEEP_TURN else "night"


def ground(slide: FamilySlide) -> str:
    """The street in front of the houses, with the river along it."""
    start = (slide.number - 1) * SLIDE_WIDTH
    by = slide.number % 3 * 40
    river = (
        f"M{44 + by} 1322C{170 + by} 1300 {280 + by} 1326 {400 + by} 1310"
        f"M{620 + by} 1326C{740 + by} 1304 {820 + by} 1320 {930 + by} 1302"
    )
    return (
        _ridge(_GROUND, start, "deep")
        + f'<path class="river" stroke-width="9" d="{river}"/>'
    )


__all__ = ["FOOT", "View", "ground", "ridge_at", "sky_of"]
