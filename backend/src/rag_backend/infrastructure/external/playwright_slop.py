"""Finds generic visual patterns on the drawn slides, from their computed styles.

What the template draws on purpose is not a pattern: the paper grain, and SVG filters
that only displace an edge. Nor is the color, font or size a person chose for a text, or
the colors they gave a slide.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import cast

from playwright.async_api import Page

from rag_backend.domain.constants.slop_rules import (
    SLOP_BLUR,
    SLOP_COLOR,
    SLOP_FEW_LAYOUTS,
    SLOP_FONT,
    SLOP_GRADIENT,
    SLOP_HEADING_COUNT,
    SLOP_HEADING_SCALE,
    SLOP_MARGIN,
    SLOP_NO_OBJECT,
    SLOP_ORB,
    SLOP_RADIUS,
    SLOP_REPEATED_LAYOUT,
    SLOP_SHADOW,
    SLOP_SIDE_BORDER,
    SLOP_TEXT_CARD,
    VISUAL_FIXES,
)
from rag_backend.domain.constants.visual_templates import (
    ETIQUETA_HAND_FAMILY,
    ETIQUETA_TYPE_FAMILY,
)
from rag_backend.domain.slide_fonts import FAMILY_NAMES
from rag_backend.infrastructure.external.playwright_geometry import GeometryViolation

_PROBE = """
({codes, colors, families, offered, slides}) => {
  const seen = new Set();
  const found = [];
  const report = (code, slide) => {
    if (seen.has(`${code}:${slide}`)) return;
    seen.add(`${code}:${slide}`);
    found.push([code, slide]);
  };
  const pixel = document.createElement('canvas').getContext('2d');
  const rgba = (color) => {
    pixel.clearRect(0, 0, 1, 1);
    pixel.fillStyle = '#000';
    pixel.fillStyle = color;
    return pixel.fillStyle;
  };
  const rgb = (color) => {
    const value = rgba(color);
    if (value.startsWith('#')) return value;
    const parts = value.match(/[\\d.]+/g).map(Number);
    if (parts[3] === 0) return null;
    return '#' + parts.slice(0, 3)
      .map((part) => part.toString(16).padStart(2, '0')).join('');
  };
  const allowed = new Set(colors.map(rgb));
  const sides = ['Top', 'Right', 'Bottom', 'Left'];
  const corners = ['TopLeft', 'TopRight', 'BottomRight', 'BottomLeft'];
  const painted = new Set([
    'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'text',
    'tspan',
  ]);
  const hasText = (node) => [...node.childNodes].some((child) =>
    child.nodeType === Node.TEXT_NODE && child.textContent.trim());
  const picked = (node, rule) => {
    const text = node.closest('slide-text');
    for (let at = text && node; at; at = at === text ? null : at.parentElement) {
      if (at.style[rule]) return true;
    }
    return false;
  };
  const target = (value) => {
    const id = value.match(/url\\(["']?#([^"')]+)/);
    return id ? document.getElementById(id[1]) : null;
  };
  const given = new Map();
  const checkColor = (color, slide) => {
    const value = rgb(color);
    if (value === null || allowed.has(value) || given.get(slide)?.has(value)) return;
    report(codes.color, slide);
  };
  const checkGradient = (value, slide) => {
    if (/radial-gradient/.test(value)) report(codes.orb, slide);
    if (/(linear|conic)-gradient|url\\(/.test(value)) report(codes.gradient, slide);
  };
  const checkPaint = (value, slide) => {
    if (value === 'none') return;
    if (!value.startsWith('url(')) return checkColor(value, slide);
    const paint = target(value);
    const orb = paint && paint.tagName === 'radialGradient';
    report(orb ? codes.orb : codes.gradient, slide);
  };
  const checkFilter = (value, slide) => {
    if (/drop-shadow/.test(value)) report(codes.shadow, slide);
    if (/blur\\(/.test(value)) report(codes.blur, slide);
    const filter = target(value);
    if (!filter) return;
    if (filter.querySelector('feDropShadow, feOffset')) report(codes.shadow, slide);
    else if (filter.querySelector('feGaussianBlur')) report(codes.blur, slide);
  };
  const checkBox = (node, style, slide) => {
    const bordered = sides.filter((side) =>
      style[`border${side}Style`] !== 'none'
      && parseFloat(style[`border${side}Width`]) > 0);
    for (const side of bordered) checkColor(style[`border${side}Color`], slide);
    if (bordered.length === 1) report(codes.side, slide);
    const outlined = style.outlineStyle !== 'none'
      && parseFloat(style.outlineWidth) > 0;
    const filled = rgb(style.backgroundColor) !== null;
    if (filled) checkColor(style.backgroundColor, slide);
    const boxed = filled || outlined || bordered.length > 1;
    if (boxed && !node.matches(slides)) report(codes.card, slide);
    const round = corners.some((corner) =>
      style[`border${corner}Radius`].split(' ').some((radius) => {
        const size = parseFloat(radius);
        return (radius.includes('%') ? size * node.offsetWidth / 100 : size) > 10;
      }));
    if (round) report(codes.radius, slide);
  };
  const checkNode = (node, slide) => {
    for (const pseudo of [null, '::before', '::after']) {
      const style = getComputedStyle(node, pseudo);
      if (pseudo && ['none', 'normal'].includes(style.content)) continue;
      checkGradient(
        style.backgroundImage + style.borderImageSource + style.maskImage, slide);
      if (style.boxShadow !== 'none' || style.textShadow !== 'none') {
        report(codes.shadow, slide);
      }
      if ((style.backdropFilter || 'none') !== 'none') report(codes.blur, slide);
      checkFilter(style.filter, slide);
      if (node instanceof HTMLElement) checkBox(node, style, slide);
    }
    const style = getComputedStyle(node);
    if (painted.has(node.tagName)) {
      if (node.tagName !== 'line') checkPaint(style.fill, slide);
      if (parseFloat(style.rx) > 10 || parseFloat(style.ry) > 10) {
        if (node.tagName === 'rect') report(codes.radius, slide);
      }
      checkPaint(style.stroke, slide);
    }
    if (!hasText(node)) return;
    if (node instanceof HTMLElement && !picked(node, 'color')) {
      checkColor(style.color, slide);
    }
    if (style.textDecorationLine !== 'none') {
      checkColor(style.textDecorationColor, slide);
    }
    if (parseFloat(style.webkitTextStrokeWidth) > 0) {
      checkColor(style.webkitTextStrokeColor, slide);
    }
    const family = style.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    const known = picked(node, 'fontFamily') ? offered : families;
    if (!known.includes(family)) report(codes.font, slide);
  };
  const checkType = (root, slide) => {
    const headings = [...root.querySelectorAll('h1, h2, h3, h4, h5, h6')];
    if (headings.length !== 1) return report(codes.headings, slide);
    const size = (node) => parseFloat(getComputedStyle(node).fontSize);
    const body = [...root.querySelectorAll('[data-copy] p, [data-points] span')];
    const sized = (node) => node.querySelector('slide-text[data-sized]');
    if (body.some((node) => size(headings[0]) < 2 * size(node)
      && !sized(headings[0]) && !sized(node))) {
      report(codes.scale, slide);
    }
  };
  const checkMargins = (root, slide) => {
    const area = root.getBoundingClientRect();
    const unit = area.width / 1080;
    const near = (a, b) => Math.abs(a - b) <= 2 * unit;
    for (const node of root.querySelectorAll('[data-copy], [data-foot]')) {
      const box = node.getBoundingClientRect();
      const kept = near(box.left - area.left, 84 * unit)
        && near(area.right - box.right, 84 * unit);
      const foot = !node.matches('[data-foot]')
        || near(area.bottom - box.bottom, 60 * unit);
      if (!kept || !foot) report(codes.margin, slide);
    }
  };
  const roots = [...document.querySelectorAll(slides)];
  for (const root of roots) {
    const slide = Number(root.dataset.etiquetaSlide);
    const names = [...root.style].filter((name) => name.startsWith('--'));
    given.set(slide, new Set(names.map((name) =>
      rgb(root.style.getPropertyValue(name).trim()))));
    const grain = root.querySelector(':scope > svg.grain');
    const nodes = [root, ...root.querySelectorAll('*')].filter((node) =>
      !node.closest('defs, clipPath, mask, filter, .print-photo')
      && !(grain && grain.childElementCount === 1 && grain.contains(node)));
    for (const node of nodes) checkNode(node, slide);
    checkType(root, slide);
    checkMargins(root, slide);
    const art = root.querySelector('[data-art]');
    const illustrated = root.dataset.composition.startsWith('object');
    if (illustrated && !(art && art.childElementCount)) report(codes.object, slide);
  }
  const layouts = roots.map((root) => root.dataset.composition);
  if (new Set(layouts).size < Math.min(3, layouts.length)) report(codes.few, null);
  layouts.forEach((layout, i) => {
    if (i > 1 && layout === layouts[i - 1] && layout === layouts[i - 2]) {
      report(codes.repeated, Number(roots[i].dataset.etiquetaSlide));
    }
  });
  return found;
}
"""
_CODES = {
    "blur": SLOP_BLUR,
    "card": SLOP_TEXT_CARD,
    "color": SLOP_COLOR,
    "few": SLOP_FEW_LAYOUTS,
    "font": SLOP_FONT,
    "gradient": SLOP_GRADIENT,
    "headings": SLOP_HEADING_COUNT,
    "margin": SLOP_MARGIN,
    "object": SLOP_NO_OBJECT,
    "orb": SLOP_ORB,
    "radius": SLOP_RADIUS,
    "repeated": SLOP_REPEATED_LAYOUT,
    "scale": SLOP_HEADING_SCALE,
    "shadow": SLOP_SHADOW,
    "side": SLOP_SIDE_BORDER,
}


async def find_visual_slop(
    page: Page, slides: str, colors: Sequence[str]
) -> list[GeometryViolation]:
    """Each pattern once per slide of the ``slides`` selector, with how to fix it.

    ``colors`` are the only ones the profile allows.
    """
    raw = await page.evaluate(
        _PROBE,
        {
            "codes": _CODES,
            "colors": list(colors),
            "families": [ETIQUETA_TYPE_FAMILY, ETIQUETA_HAND_FAMILY],
            "offered": FAMILY_NAMES,
            "slides": slides,
        },
    )
    return [
        GeometryViolation(
            code=code, slide_number=slide, message=VISUAL_FIXES[code], blocking=True
        )
        for code, slide in cast(list[tuple[str, int | None]], raw)
    ]


__all__ = ["find_visual_slop"]
