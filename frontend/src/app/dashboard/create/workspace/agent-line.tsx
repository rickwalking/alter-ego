"use client";

import { useTranslations } from "next-intl";
import { NEON_BORDER_FOCUS, NEON_CYAN_DIM, TEXT } from "@/constants/neon";
import {
  AgentFace,
  useAgentName,
  type StudioRole,
} from "@/modules/studio-team";

const BOX_STYLE = {
  background: NEON_CYAN_DIM,
  borderColor: NEON_BORDER_FOCUS,
  color: TEXT,
} as const;

const BOXED = {
  className: "flex gap-4 rounded-md border p-4 text-sm",
  style: BOX_STYLE,
  face: "large",
  words: "min-w-0 flex-1 space-y-1",
  line: "break-words text-base",
} as const;

const PLAIN = {
  className: "flex gap-3 px-1 text-sm",
  style: { color: TEXT },
  face: "medium",
  words: "min-w-0 flex-1",
  line: "break-words",
} as const;

export interface AgentLineProps {
  role: StudioRole;
  /** What they say. */
  line: string;
  facts?: readonly string[];
  /** Whether they are at it now. */
  working?: boolean;
  /** Without a box and smaller, for a place that has its own frame. */
  plain?: boolean;
  testId?: string;
  children?: React.ReactNode;
}

/** One person of the team with their portrait, saying one line. */
export function AgentLine({
  role,
  line,
  facts = [],
  working = false,
  plain = false,
  testId,
  children,
}: Readonly<AgentLineProps>): React.JSX.Element {
  const roleName = useTranslations("studioTeam.roles");
  const name = useAgentName()(role) ?? roleName(role);
  const shape = plain ? PLAIN : BOXED;
  return (
    <div className={shape.className} style={shape.style} data-testid={testId}>
      <AgentFace
        key={role}
        role={role}
        name={name}
        size={shape.face}
        working={working}
      />
      <div className={shape.words}>
        <div role="status">
          <p className="font-semibold">{name}</p>
          <p className={shape.line}>{line}</p>
        </div>
        {facts.length > 0 ? (
          <p className="tabular-nums opacity-80" data-testid="run-facts">
            {facts.join(" · ")}
          </p>
        ) : null}
        {children}
      </div>
    </div>
  );
}
