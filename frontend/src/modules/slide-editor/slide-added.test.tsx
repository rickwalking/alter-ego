/** Gherkin: tests/features/added-texts-ae0762.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { MOST_ADDED } from "./constants";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
let api: SlideEditorApi;

const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const drawn = (): Document =>
  screen.getByTitle<HTMLIFrameElement>(/type on a text to change it/)
    .contentDocument!;
const savedLists = (lists: Record<string, string[]>): Promise<void> =>
  waitFor(() => expect(api.slides[0]?.lists).toEqual(lists), PATIENT);

async function open(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  fireEvent.load(await screen.findByTitle(/type on a text to change it/));
  await waitFor(() => expect(drawn().body).toHaveTextContent("Quem recebe"));
}

function withAdded(count: number, icon = ""): void {
  const slide = api.slides[0]!;
  const texts: Record<string, string> = {};
  for (let at = 0; at < count; at += 1) {
    texts[`added[${at}].title`] = `Note ${at + 1}`;
    texts[`added[${at}].body`] = "";
  }
  slide.lists = { added: Array.from({ length: count }, () => icon) };
  slide.texts = {
    pt: { ...slide.texts.pt, ...texts },
    en: { ...slide.texts.en, ...texts },
  };
}

beforeEach(() => {
  api = new SlideEditorApi();
});

describe("an added text", () => {
  // Scenario: Add a text
  it("is written at once, saved, and taken away by undo", async () => {
    await open();
    await press("Add a text");
    await userEvent.keyboard("My view");
    await waitFor(
      () => expect(api.slides[0]?.texts.pt?.["added[0].title"]).toBe("My view"),
      PATIENT,
    );
    await savedLists({ added: [""] });
    expect(
      screen.getByRole("region", { name: "Your text 1" }),
    ).toBeInTheDocument();
    await press("Undo");
    await press("Undo");
    await savedLists({});
    expect(api.slides[0]?.texts.pt).not.toHaveProperty("added[0].title");
  });

  // Scenario: A bullet with an icon
  it("starts with an icon, and gets another one or none", async () => {
    await open();
    await press("Add a bullet with an icon");
    await savedLists({ added: ["circle-check"] });
    await press("Change the icon of your text 1");
    await press("Rocket");
    await savedLists({ added: ["rocket"] });
    await press("Change the icon of your text 1");
    await press("No icon");
    await savedLists({ added: [""] });
  });

  // Scenario: Delete the last one
  it("is deleted with its place", async () => {
    withAdded(1);
    api.slides[0]!.look = {
      ...api.slides[0]!.look,
      moves: { "added[0]": { x: 5, y: 9 } },
    };
    await open();
    expect(
      screen.queryByRole("button", { name: /Move your text 1/ }),
    ).toBeNull();
    await press("Delete your text 1");
    await savedLists({});
    expect(api.slides[0]?.look.moves).toEqual({});
  });

  // Scenario: Place on the slide
  it("lies where it is moved, and has no place to go back to", async () => {
    withAdded(1);
    await open();
    const item = drawn().createElement("div");
    item.dataset.added = "0";
    drawn().querySelector(".slide")!.append(item);
    await press(/^Text Note 1/);
    await press("Move down");
    await waitFor(
      () =>
        expect(api.slides[0]?.look.moves).toEqual({
          "added[0]": { x: 0, y: 10 },
        }),
      PATIENT,
    );
    expect(
      screen.queryByRole("button", { name: "Back to its original place" }),
    ).toBeNull();
  });

  // Scenario: No more room or no changes
  it("is the last when the slide has six", async () => {
    withAdded(MOST_ADDED);
    await open();
    expect(screen.getByRole("button", { name: "Add a text" })).toBeDisabled();
    expect(
      screen.getByText("A slide takes up to 6 texts of your own."),
    ).toBeVisible();
  });

  it("cannot come to a published carousel", async () => {
    api.textsFinal = true;
    await open();
    expect(screen.queryByRole("button", { name: "Add a text" })).toBeNull();
    expect(screen.queryByText("Your own texts")).toBeNull();
  });
});
