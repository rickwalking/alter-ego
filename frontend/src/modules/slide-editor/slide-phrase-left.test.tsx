/** Gherkin: tests/features/voice-phrases-translated-ae0798.feature */
import { screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

// Scenario: Shown in both languages of the page
it("names the phrase that stayed in Portuguese", async () => {
  const api = new SlideEditorApi();
  api.found = [
    {
      code: "phrase_not_translated",
      message: "Left in Portuguese: minha querida; gente",
      slide_index: 1,
      locale: "en",
      field: "body",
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
    within(checks).getByText(/stayed in Portuguese.*“minha querida; gente”/),
  ).toBeVisible();
});

it("has the words in both languages of the page", () => {
  for (const messages of [en, pt]) {
    expect(messages.slideEditor.issues.phrase_not_translated).toMatch(/:$/);
  }
});
