/** Gherkin: tests/features/launch-homepage-ae0674.feature */
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { HomeSectionLink } from "@/components/layout/home-section-link";

const scrollIntoView = vi.fn();

// Scenario: Section links work from every public page
describe("HomeSectionLink", () => {
  beforeEach(() => {
    scrollIntoView.mockReset();
    Element.prototype.scrollIntoView = scrollIntoView;
    render(
      <>
        <HomeSectionLink section="work">Work</HomeSectionLink>
        <section id="work" />
      </>,
    );
  });
  afterEach(() => {
    window.history.replaceState(null, "", "/");
  });

  it("scrolls to the section on the homepage", () => {
    const link = screen.getByRole("link", { name: "Work" });
    expect(link).toHaveAttribute("href", "/#work");
    fireEvent.click(link);
    expect(scrollIntoView).toHaveBeenCalledOnce();
  });

  it("leaves other pages to the router", () => {
    window.history.replaceState(null, "", "/partners");
    fireEvent.click(screen.getByRole("link", { name: "Work" }));
    expect(scrollIntoView).not.toHaveBeenCalled();
  });

  it.each(["metaKey", "ctrlKey", "shiftKey", "altKey"])(
    "does not scroll when %s opens the link elsewhere",
    (key) => {
      fireEvent.click(screen.getByRole("link", { name: "Work" }), {
        [key]: true,
      });
      expect(scrollIntoView).not.toHaveBeenCalled();
    },
  );
});
