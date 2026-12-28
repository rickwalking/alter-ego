/** Gherkin: tests/features/move-parts-ae0760.feature */
import { describe, expect, it } from "vitest";
import { NO_LOOK } from "@/schemas/slide-look";
import type { SlideWork } from "@/schemas/slide-editor";
import {
  elementsOf,
  isLoose,
  isPoint,
  looseAt,
  moveOf,
  partOf,
  showMoves,
  stepped,
  withMove,
} from "./moves";
import { movedPoint, pointsOf, withPoints } from "./points";
import { snapped } from "./snap";

const SLIDE = { left: 0, top: 0, right: 1080, bottom: 1350 };

function page(inner: string): Document {
  const made = document.implementation.createHTMLDocument();
  made.body.innerHTML = `<div class="ig-slide-inner"><section>${inner}</section></div>`;
  return made;
}

describe("a move", () => {
  // Scenario: A coloured point that was moved
  it("leaves a point of the paper template at its own place when shown again", () => {
    const slide = page(
      `<ul class="points"><li style="left:600px;top:635px">One</li></ul>
      <div class="added-item" data-added="0">Two</div>`,
    );
    const point = slide.querySelector("li")!;
    const added = slide.querySelector<HTMLElement>(".added-item")!;
    const moved = { x: 10, y: 20 };
    const look = {
      ...NO_LOOK,
      moves: { "features[0]": moved, "added[0]": moved },
    };
    showMoves(slide, look);
    showMoves(slide, look);
    expect(point.style.left).toBe("600px");
    expect(point.style.transform).toContain("20");
    expect(added.style.left).toContain("100");
    showMoves(slide, NO_LOOK);
    expect(point.style.top).toBe("635px");
    expect(point.style.transform).toBe("");
    expect(added.style.left).toBe("");
  });

  // Scenario: Drag a text
  it("is kept inside the slide, and not at all when it is back", () => {
    const far = withMove(NO_LOOK, "body", { x: 5000.4, y: -10.6 });
    expect(moveOf(far, "body")).toEqual({ x: 1080, y: -11 });
    const both = withMove(far, "heading", { x: 1, y: 0 });
    expect(withMove(both, "body", { x: 0, y: 0 }).moves).toEqual({
      heading: { x: 1, y: 0 },
    });
    expect(moveOf(NO_LOOK, "body")).toEqual({ x: 0, y: 0 });
  });

  // Scenario: Move without dragging
  it("goes a small step, or a large one", () => {
    expect(stepped({ x: 5, y: 5 }, "ArrowUp")).toEqual({ x: 5, y: -5 });
    expect(stepped({ x: 5, y: 5 }, "ArrowRight", true)).toEqual({
      x: 55,
      y: 5,
    });
  });

  // Scenario: Line up with something
  it("snaps to the middle of the slide and to another text", () => {
    const box = { left: 100, top: 100, right: 300, bottom: 150 };
    const others = [{ left: 90, top: 800, right: 400, bottom: 900 }];
    const place = { slide: SLIDE, others };
    expect(snapped({ x: 335, y: 200 }, box, place)).toEqual({
      move: { x: 340, y: 200 },
      across: 540,
      down: null,
    });
    expect(snapped({ x: -6, y: 655 }, box, place)).toEqual({
      move: { x: -10, y: 650 },
      across: 90,
      down: 800,
    });
    expect(snapped({ x: 60, y: 30 }, box, place).move).toEqual({
      x: 60,
      y: 30,
    });
  });
});

describe("a part", () => {
  // Scenario: A whole point moves
  it("is the point of a text, or the text", () => {
    expect(partOf("features[1].body")).toBe("features[1]");
    expect(partOf("heading")).toBe("heading");
    expect(isPoint("features[1]")).toBe(true);
    expect(isPoint("heading")).toBe(false);
    expect(isLoose("label")).toBe(true);
    expect(isLoose(null)).toBe(false);
  });

  it("is found with what is drawn apart from its texts", () => {
    const paper = page(
      '<svg class="art"><g class="label"></g><g class="label" id="tag"></g></svg><ul class="points"><li></li><li id="point"></li></ul>',
    );
    expect(elementsOf(paper, "features[1]").map(({ id }) => id)).toEqual([
      "point",
      "tag",
    ]);
    expect(elementsOf(paper, "heading")).toEqual([]);
  });

  // Scenario: The label and the drawing
  it("can be the label or the drawing", () => {
    const drawn = page(
      '<b class="look-label"><i>Novo</i></b><svg><g data-art=""><path/></g></svg><p>x</p>',
    );
    expect(looseAt(drawn.querySelector("i"))).toBe("label");
    expect(looseAt(drawn.querySelector("path"))).toBe("drawing");
    expect(looseAt(drawn.querySelector("p"))).toBeNull();
    expect(looseAt(null)).toBeNull();
    expect(elementsOf(drawn, "label")).toHaveLength(1);
    expect(elementsOf(drawn, "drawing")).toHaveLength(1);
  });

  it("shows where it is now, not where the drawing has it", () => {
    const drawn = page(
      '<style data-moves></style><h2><i data-edit="heading">x</i></h2><ul class="points"><li></li></ul>',
    );
    const title = drawn.querySelector("h2");
    const point = drawn.querySelector("li");
    const section = drawn.querySelector("section");
    showMoves(drawn, {
      ...NO_LOOK,
      moves: { heading: { x: 10, y: -20 }, "features[0]": { x: 3, y: 4 } },
    });
    expect(drawn.querySelector("style")?.getAttribute("media")).toBe("not all");
    expect(title?.style.getPropertyValue("translate")).toBe(
      "calc(10 * var(--px, 1px)) calc(-20 * var(--px, 1px))",
    );
    expect(point?.style.getPropertyValue("transform")).toContain("translate(");
    expect(section?.style.overflow).toBe("visible");
    showMoves(drawn, NO_LOOK);
    expect(title?.style.getPropertyValue("translate")).toBe("");
    expect(point?.style.getPropertyValue("transform")).toBe("");
    expect(section?.style.overflow).toBe("");
  });

  // Scenario: A whole point moves
  it("takes its move along in the list", () => {
    const slide: SlideWork = {
      index: 1,
      texts: { pt: {} },
      sizes: {},
      approved: false,
      look: {
        ...NO_LOOK,
        moves: { "features[0]": { x: 9, y: 9 }, heading: { x: 1, y: 1 } },
      },
      lists: { features: ["eye", "rocket"] },
    };
    const points = pointsOf(slide, "features");
    const turned = withPoints(slide, "features", movedPoint(points, 0, 1));
    expect(turned.look.moves).toEqual({
      heading: { x: 1, y: 1 },
      "features[1]": { x: 9, y: 9 },
    });
    const left = withPoints(slide, "features", points.slice(1));
    expect(left.look.moves).toEqual({ heading: { x: 1, y: 1 } });
  });
});
