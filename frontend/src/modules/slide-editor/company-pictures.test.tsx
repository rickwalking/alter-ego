/** Gherkin: tests/features/company-picture-styles-ae0814.feature */
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { withLookOnAll } from "./lib/look";
import { NEW_BACKDROP } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 4000 };
let api: SlideEditorApi;

const press = async (name: string): Promise<void> =>
  userEvent.click(await screen.findByRole("button", { name }));

const savedBackdrop = (found: unknown): Promise<void> =>
  waitFor(() => expect(api.slides[0]?.look.backdrop).toEqual(found), PATIENT);

beforeEach(async () => {
  api = new SlideEditorApi();
  api.prints = [1];
  api.backgrounds = false;
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press("Look");
});

// Scenario: A generated picture in the editor
it("offers another picture, a new one and the filters", async () => {
  for (const name of ["Change the picture", "Ask for a new picture"]) {
    expect(await screen.findByRole("button", { name })).toBeVisible();
  }
  expect(
    screen.getByRole("slider", { name: "Brightness" }),
  ).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Use a photo" })).toBeNull();
});

// Scenario: Back to the drawing and to the picture again
it("goes back to the drawing and to the picture again", async () => {
  await press("Back to the drawing");
  await savedBackdrop(expect.objectContaining({ source: "flat" }));
  expect(screen.getByText(/shows the design's drawing/)).toBeVisible();
  expect(screen.queryByRole("slider", { name: "Brightness" })).toBeNull();
  await press("Back to the picture");
  await savedBackdrop(null);
});

// Scenario: The colours of one slide on all of them
it("leaves each slide its picture or its drawing", () => {
  const [first, second, ...others] = api.slides;
  if (first === undefined || second === undefined) {
    throw new Error("the deck has two slides or more");
  }
  const drawn = {
    ...first,
    look: {
      ...first.look,
      backdrop: { ...NEW_BACKDROP, source: "flat" as const, brightness: 60 },
    },
  };
  const all = withLookOnAll([drawn, second, ...others], drawn, false);
  expect(all[1]?.look.backdrop).toMatchObject({
    source: "picture",
    brightness: 60,
  });
  const back = withLookOnAll([drawn, second, ...others], second, false);
  expect(back[0]?.look.backdrop).toMatchObject({
    source: "flat",
    brightness: 100,
  });
});
