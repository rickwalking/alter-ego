/** Gherkin: tests/features/agent-portraits-ae0717.feature */
import { statSync } from "node:fs";
import { join } from "node:path";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { STUDIO_ROLE_VALUES } from "@/schemas/studio-team";
import { ROLE_PORTRAITS } from "./constants";
import { AgentFace } from "./index";

const MOST_BYTES = 120 * 1024;

function portrait(container: HTMLElement): HTMLImageElement {
  const image = container.querySelector("img");
  if (!image) throw new Error("no portrait is shown");
  return image;
}

const pathOf = (image: HTMLImageElement): string => new URL(image.src).pathname;

describe("the portrait of a member", () => {
  // Scenario: The team is shown with its portraits
  it.each(STUDIO_ROLE_VALUES)("shows the one of the role: %s", (role) => {
    const { container } = render(<AgentFace role={role} name="Zaya" />);
    expect(pathOf(portrait(container))).toBe(`/studio-team/${role}.webp`);
    expect(container.textContent).toBe("");
  });

  // Scenario: A renamed member keeps the portrait
  it("stays when the member gets another name", () => {
    const { container, rerender } = render(
      <AgentFace role="writing" name="Lia" />,
    );
    rerender(<AgentFace role="writing" name="Bento" />);
    expect(pathOf(portrait(container))).toBe(ROLE_PORTRAITS.writing);
  });

  // Scenario: A portrait that cannot be loaded
  it("gives way to the first letter when it cannot be loaded", () => {
    const { container } = render(<AgentFace role="writing" name="bento" />);
    fireEvent.error(portrait(container));
    expect(container.querySelector("img")).toBeNull();
    expect(container).toHaveTextContent(/^B$/);
  });

  // Scenario: A screen reader hears the name once
  it("is skipped by a screen reader", () => {
    render(<AgentFace role="review" name="Lauren" />);
    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.queryByRole("presentation")).toBeNull();
  });

  // Scenario: Every role has a stored portrait
  it("is stored for every role, and the six are light", () => {
    const sizes = STUDIO_ROLE_VALUES.map(
      (role) =>
        statSync(join(process.cwd(), "public", ROLE_PORTRAITS[role])).size,
    );
    expect(Math.min(...sizes)).toBeGreaterThan(0);
    expect(sizes.reduce((sum, size) => sum + size, 0)).toBeLessThanOrEqual(
      MOST_BYTES,
    );
  });
});
