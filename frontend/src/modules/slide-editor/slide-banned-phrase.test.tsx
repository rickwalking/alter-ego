/** Gherkin: tests/features/own-banned-phrases-ae0764.feature */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

// Scenario: Shown on the page
it("names the phrase and lets the slide be approved", async () => {
  const api = new SlideEditorApi();
  api.found = [
    {
      code: "own_banned_phrase",
      message: "On your list of banned phrases: jornada; game changer",
      slide_index: 1,
      locale: "pt",
      field: "heading",
      blocking: false,
    },
  ];
  api.serve();
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  const checks = screen.getByRole("region", { name: "Before you approve" });
  expect(
    within(checks).getByText(/approve it as it is: “jornada; game changer”/),
  ).toBeVisible();
  await userEvent.click(screen.getByRole("button", { name: /^Approve slide/ }));
  await waitFor(() => expect(api.slides[0]?.approved).toBe(true));
});
