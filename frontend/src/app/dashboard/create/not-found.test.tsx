/** Gherkin: tests/features/finish-after-reload-ae0723.feature */
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { renderWithProviders } from "@/test/utils";
import CarouselNotFound, { generateMetadata } from "./not-found";

vi.mock("next-intl/server", () => ({
  getTranslations: vi.fn((namespace: string) =>
    Promise.resolve((key: string) => `${namespace}.${key}`),
  ),
}));

// Scenario: A carousel that does not exist
describe("a carousel that does not exist", () => {
  it("says so and leads back to the carousels", () => {
    renderWithProviders(<CarouselNotFound />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Carousel not found",
    );
    expect(screen.getByRole("link")).toHaveAttribute(
      "href",
      DASHBOARD_ROUTES.WORKFLOW,
    );
  });

  it("names it in the title", async () => {
    expect((await generateMetadata()).title).toContain(
      "pageTitles.carouselNotFound",
    );
  });
});
