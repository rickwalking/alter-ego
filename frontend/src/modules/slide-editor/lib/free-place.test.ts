/** Gherkin: tests/features/added-texts-ae0762.feature */
import { describe, expect, it } from "vitest";
import { freePlace, livePage } from "./free-place";

type Place = [top: number, bottom: number];
const LEFT = 40;

function put(element: Element, [top, bottom]: Place, left = LEFT): void {
  element.getBoundingClientRect = () =>
    new DOMRect(left, top, 500, bottom - top);
}

/** A slide of 1080 by 1350 with a title, other words and a drawing at these places. */
function slide(title: Place, words?: Place, drawing?: Place): Document {
  const page = document.implementation.createHTMLDocument();
  page.body.innerHTML = `<div class="ig-slide-inner"><h2 data-edit="heading">Title</h2>
    <p>Words</p><svg data-art></svg></div>`;
  const find = (selector: string): Element => page.querySelector(selector)!;
  find(".ig-slide-inner").getBoundingClientRect = () =>
    new DOMRect(0, 0, 1080, 1350);
  put(find("h2"), title);
  put(find("p"), words ?? [0, 0]);
  put(find("svg"), drawing ?? [0, 0]);
  return page;
}

// Scenario: A free place
describe("the place of a new text", () => {
  it("is below the texts and in line with the title", () => {
    expect(freePlace(slide([100, 300]), [])).toEqual({ x: -50, y: 234 });
  });

  it("is below what was added before, drawn or not", () => {
    const first = freePlace(slide([100, 300]), []);
    expect(freePlace(slide([100, 300]), [first]).y).toBeGreaterThan(
      first.y + 130,
    );
  });

  it("is above the texts when there is no room below", () => {
    expect(freePlace(slide([700, 1300]), []).y).toBe(0);
  });

  it("is beside the drawing if it can be, else on it", () => {
    expect(freePlace(slide([100, 200], undefined, [150, 700]), []).y).toBe(634);
    expect(freePlace(slide([1000, 1300], undefined, [0, 990]), []).y).toBe(0);
  });

  it("takes the room of one line before it lies on the drawing", () => {
    const { y } = freePlace(slide([900, 1100], undefined, [90, 890]), []);
    expect(y).toBeGreaterThanOrEqual(1022);
  });

  it("is not on the edge of a card", () => {
    const page = slide([100, 300]);
    const card = page.createElement("div");
    card.className = "closing-card";
    page.querySelector(".ig-slide-inner")!.append(card);
    put(card, [80, 500]);
    expect(freePlace(page, []).y).toBeGreaterThanOrEqual(434);
  });

  it("is not on a photo of a person, but may be on the background", () => {
    const page = slide([90, 200]);
    const photo = page.createElement("img");
    page.querySelector(".ig-slide-inner")!.append(photo);
    photo.getBoundingClientRect = () => new DOMRect(400, 220, 200, 300);
    expect(freePlace(page, []).y).toBeGreaterThanOrEqual(454);
    photo.getBoundingClientRect = () => new DOMRect(0, 0, 1080, 1350);
    expect(freePlace(page, []).y).toBe(134);
  });

  it("is a little below the last one on a full slide", () => {
    const full = slide([90, 700], [710, 1300]);
    const places = [0, 1, 2].map(
      (count) =>
        freePlace(
          full,
          Array.from({ length: count }, () => ({ x: 0, y: 0 })),
        ).y,
    );
    expect(places).toEqual([0, 70, 140]);
  });

  it("is at the start of a slide full of words or not drawn", () => {
    expect(freePlace(slide([90, 700], [710, 1300]), []).y).toBe(0);
    expect(freePlace(null, [])).toEqual({ x: 0, y: 0 });
    expect(livePage()).toBeNull();
  });
});
