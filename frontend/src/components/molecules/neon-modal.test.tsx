/** Gherkin: tests/features/picture-dialog-ae0768.feature */
import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { NeonModal } from "./neon-modal";

function show(size?: "md" | "wide"): HTMLElement {
  render(
    <NeonModal open onClose={vi.fn()} title="Pictures" size={size}>
      <p>Many pictures</p>
    </NeonModal>,
  );
  return screen.getByRole("heading", { name: "Pictures" }).parentElement!;
}

// Scenario: A dialog to look through
it("keeps the title and the footer in place in a wide dialog", () => {
  const card = show("wide");
  expect(card).toHaveClass("lg:max-w-[1100px]", "overflow-hidden");
  const moving = screen.getByText("Many pictures").parentElement;
  expect(moving).toHaveClass("overflow-y-auto");
  expect(moving).not.toContainElement(screen.getByRole("heading"));
  expect(moving).not.toContainElement(
    screen.getByRole("button", { name: "Close" }),
  );
});

// Scenario: A dialog to look through
it("keeps the size of the other dialogs", () => {
  const card = show();
  expect(card).toHaveClass("max-w-lg", "overflow-y-auto");
  expect(screen.getByText("Many pictures").parentElement).toBe(card);
});
