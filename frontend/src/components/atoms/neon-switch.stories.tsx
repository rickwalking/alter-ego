import type { Meta, StoryObj } from "@storybook/react";
import { NeonSwitch } from "./neon-switch";

const meta = {
  title: "Atoms/NeonSwitch",
  component: NeonSwitch,
  tags: ["autodocs"],
  args: {
    "aria-label": "Autopilot",
    checked: false,
    onChange: () => undefined,
  },
} satisfies Meta<typeof NeonSwitch>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Off: Story = {};
export const On: Story = { args: { checked: true } };
export const Disabled: Story = { args: { disabled: true } };
