import { screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import pt from "@/i18n/locales/pt.json";
import type { CarouselProjectResponse } from "@/schemas/carousel";
import { render } from "@/test/utils";
import { RegenerateStrategySection } from "./regenerate-strategy-section";

/** Gherkin: tests/features/review-without-files-ae0751.feature */

afterEach(() => vi.unstubAllGlobals());

// Scenario: Names and points in the language of the page
it("takes the layout names from the page's texts, without emoji", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(Response.json({ strategies: [] }))),
  );
  const { container } = render(
    <RegenerateStrategySection
      project={{ slide_layout_strategy: null } as CarouselProjectResponse}
      projectId="p1"
    />,
  );
  await waitFor(() => expect(screen.getByText("Listicle")).toBeVisible());
  expect(container.textContent).not.toMatch(/\p{Extended_Pictographic}/u);
  expect(pt.create.templates.hero_content.name).toBe("Lista");
});

// Scenario: Names and points in the language of the page
it("has the point about the first person in Portuguese", () => {
  const { codes } = pt.editorialWorkflow.review.fieldErrors;
  expect(codes.first_person_missing).toMatch(/primeira pessoa/);
});
