import { withAlpha } from "@/constants/neon";
import { ROLE_COLORS } from "../constants";
import type { AgentFaceProps } from "../types";

/** The first letter of a member's name, in the colour of their step. */
export function AgentFace({
  role,
  name,
}: Readonly<AgentFaceProps>): React.ReactElement {
  const color = ROLE_COLORS[role];
  return (
    <span
      aria-hidden="true"
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold"
      style={{ color, background: withAlpha(color, 0.15) }}
    >
      {name.charAt(0).toUpperCase()}
    </span>
  );
}
