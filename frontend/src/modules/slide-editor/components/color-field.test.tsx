/** Gherkin: tests/features/small-studio-fixes-ae0785.feature */
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ColorField } from "./color-field";

// Scenario: Removing a color with the thumb
it("removes the color with a control wide enough for a thumb", () => {
  const onClear = vi.fn();
  render(
    <ColorField
      label="Cor"
      value="#ff0000"
      onChange={vi.fn()}
      onClear={onClear}
    />,
  );
  const remove = screen.getByRole("button");
  expect(remove).toHaveClass("min-h-11", "min-w-11");
  fireEvent.click(remove);
  expect(onClear).toHaveBeenCalledTimes(1);
});
