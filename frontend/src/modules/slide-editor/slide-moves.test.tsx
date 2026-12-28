/** Gherkin: tests/features/move-parts-ae0760.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { SlideLook } from "@/schemas/slide-look";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const drawn = (): Document =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/)
    .contentDocument!;
const handle = (): HTMLButtonElement | null =>
  drawn().querySelector<HTMLButtonElement>("[data-move-handle]");
const titlePlace = (): string | undefined =>
  drawn().querySelector<HTMLElement>("h2")?.style.getPropertyValue("translate");
const savedAs = (moves: SlideLook["moves"]): Promise<void> =>
  waitFor(() => expect(api.slides[0]?.look.moves).toEqual(moves), PATIENT);

function drag(to: { x: number; y: number }, end = "pointerup"): void {
  const grip = handle()!;
  grip.setPointerCapture = vi.fn();
  const send = (name: string, x: number, y: number): void => {
    fireEvent(
      grip,
      new MouseEvent(name, { bubbles: true, clientX: x, clientY: y }),
    );
  };
  send("pointerdown", 0, 0);
  send("pointermove", to.x, to.y);
  send(end, to.x, to.y);
}

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  fireEvent.load(await screen.findByTitle(/type on a text to change it/));
  await waitFor(() => expect(drawn().body).toHaveTextContent("Quem recebe"));
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("a selected text", () => {
  // Scenario: Drag a text
  it("goes where its handle is dragged, and one undo brings it back", async () => {
    await open();
    expect(handle()).toBeNull();
    await press(/^Title/);
    await waitFor(() => expect(handle()).not.toBeNull());
    drag({ x: 1, y: 1 });
    expect(titlePlace()).toBe("");
    drag({ x: 40, y: -60 });
    expect(titlePlace()).toContain("calc(40 * var(--px, 1px))");
    expect(drawn().querySelector("[data-move-guide]")).toBeNull();
    await savedAs({ heading: { x: 40, y: -60 } });
    await press("Undo");
    await savedAs({});
    expect(titlePlace()).toBe("");
  });

  it("stays when the drag is broken off", async () => {
    await open();
    await press(/^Title/);
    await waitFor(() => expect(handle()).not.toBeNull());
    drag({ x: 40, y: -60 }, "pointercancel");
    expect(titlePlace()).toContain("calc(0 * var(--px, 1px))");
    expect(api.saves).toEqual([]);
  });

  // Scenario: Move without dragging
  it("moves with the arrows and goes back to its place", async () => {
    await open();
    await press(/^Title/);
    await press("Move down");
    await savedAs({ heading: { x: 0, y: 10 } });
    fireEvent.keyDown(handle()!, { key: "ArrowRight", shiftKey: true });
    await savedAs({ heading: { x: 50, y: 10 } });
    fireEvent.keyDown(handle()!, { key: "a" });
    await press("Back to its original place");
    await savedAs({});
    expect(
      screen.queryByRole("button", { name: "Back to its original place" }),
    ).toBeNull();
  });

  // Scenario: Nothing to move
  it("has no handle on a slide that takes no change", async () => {
    api.running = true;
    await open();
    await press(/^Title/);
    expect(screen.getByRole("button", { name: "Move down" })).toBeDisabled();
    expect(handle()).toBeNull();
  });
});

describe("the drawing of a template", () => {
  // Scenario: The label and the drawing
  it("is selected with a click and moves like a text", async () => {
    await open();
    const art = drawn().createElement("figure");
    art.setAttribute("data-art", "");
    drawn().querySelector(".slide")!.append(art);
    fireEvent.click(art);
    expect(
      await screen.findByRole("heading", { name: "Drawing" }),
    ).toBeVisible();
    await press("Move left");
    await savedAs({ drawing: { x: -10, y: 0 } });
  });
});
