/** Gherkin: tests/features/missing-pictures-ae0738.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const MISSING = "The picture of slide 2 was not made";
const LATER = "The pictures are made from them";
let api: SlideEditorApi;

async function openSecond(): Promise<void> {
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await waitFor(() =>
    expect(
      screen.getByTitle(/type on a text to change it/),
    ).toBeInTheDocument(),
  );
  fireEvent.load(screen.getByTitle(/type on a text to change it/));
  await userEvent.click(screen.getByRole("button", { name: /^Slide 2/ }));
}

beforeEach(() => {
  api = new SlideEditorApi();
  api.withoutPicture = [2];
});

describe("a slide without its picture", () => {
  // Scenario: A slide says that its picture is missing
  it("says so and offers a new try", async () => {
    api.stage = "pictures";
    await openSecond();
    expect(await screen.findByText(new RegExp(MISSING))).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Make the picture again" }),
    ).toHaveAttribute(
      "href",
      DASHBOARD_ROUTES.CREATE_WORKSPACE(EDITED_PROJECT),
    );
    expect(screen.getAllByText("No picture")).toHaveLength(1);
  });

  // Scenario: A finished slide lost its picture
  it("asks for another one here once the slides are finished", async () => {
    api.stage = "finished";
    await openSecond();
    expect(
      await screen.findByText(/Choose or ask for one under Visual/),
    ).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Make the picture again" })).toBe(
      null,
    );
  });

  // Scenario: Before the pictures are made, nothing is wrong
  it("is expected while the texts are reviewed", async () => {
    api.pictures = { state: "asked", reason: null, detail: "", low_voice: [] };
    await openSecond();
    expect(await screen.findByText(new RegExp(LATER))).toBeInTheDocument();
    expect(screen.queryByText("No picture")).not.toBeInTheDocument();
  });

  it("says nothing while the pictures are being made", async () => {
    api.stage = "pictures";
    api.pictures = { state: "making", reason: null, detail: "", low_voice: [] };
    api.running = true;
    await openSecond();
    expect(screen.queryByText(new RegExp(MISSING))).not.toBeInTheDocument();
  });
});
