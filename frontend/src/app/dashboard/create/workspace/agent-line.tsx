"use client";

import { useTranslations } from "next-intl";
import { NEON_BORDER_FOCUS, NEON_CYAN_DIM, TEXT } from "@/constants/neon";
import {
  AgentFace,
  useAgentName,
  type StudioRole,
} from "@/modules/studio-team";

export interface AgentLineProps {
  role: StudioRole;
  /** What they say. */
  line: string;
  facts?: readonly string[];
  /** Whether they are at it now. */
  working?: boolean;
  testId?: string;
  children?: React.ReactNode;
}

/** One person of the team with their portrait, saying one line. */
export function AgentLine({
  role,
  line,
  facts = [],
  working = false,
  testId,
  children,
}: Readonly<AgentLineProps>): React.JSX.Element {
  const roleName = useTranslations("studioTeam.roles");
  const name = useAgentName()(role) ?? roleName(role);
  return (
    <div
      className="flex gap-4 rounded-md border p-4 text-sm"
      style={{
        background: NEON_CYAN_DIM,
        borderColor: NEON_BORDER_FOCUS,
        color: TEXT,
      }}
      data-testid={testId}
    >
      <AgentFace
        key={role}
        role={role}
        name={name}
        size="large"
        working={working}
      />
      <div className="min-w-0 flex-1 space-y-1">
        <div role="status">
          <p className="font-semibold">{name}</p>
          <p className="break-words text-base">{line}</p>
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
