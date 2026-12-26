import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { NeonSwitch } from "./neon-switch";

const theSwitch = (): HTMLElement =>
  screen.getByRole("switch", { name: "Autopilot" });

describe("NeonSwitch", () => {
  it.each([true, false])("says it is %s and asks for the other", async (on) => {
    const change = vi.fn<(checked: boolean) => void>();
    render(
      <NeonSwitch aria-label="Autopilot" checked={on} onChange={change} />,
    );
    expect(theSwitch()).toHaveAttribute("aria-checked", String(on));
    await userEvent.click(theSwitch());
    expect(change).toHaveBeenCalledExactlyOnceWith(!on);
  });

  it("is turned with the keyboard", async () => {
    const change = vi.fn<(checked: boolean) => void>();
    render(
      <NeonSwitch aria-label="Autopilot" checked={false} onChange={change} />,
    );
    await userEvent.tab();
    expect(theSwitch()).toHaveFocus();
    await userEvent.keyboard(" ");
    expect(change).toHaveBeenCalledExactlyOnceWith(true);
  });

  it("does nothing while disabled", async () => {
    const change = vi.fn<(checked: boolean) => void>();
    render(
      <NeonSwitch
        aria-label="Autopilot"
        checked={false}
        onChange={change}
        disabled
      />,
    );
    await userEvent.click(theSwitch());
    expect(change).not.toHaveBeenCalled();
  });
});
