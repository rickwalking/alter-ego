"use client";

import Image from "next/image";
import { useState } from "react";
import { withAlpha } from "@/constants/neon";
import { PORTRAIT_SIZE_PX, ROLE_COLORS, ROLE_PORTRAITS } from "../constants";
import type { AgentFaceProps } from "../types";

/** The portrait of a member's role, or the first letter of the name without it. */
export function AgentFace({
  role,
  name,
}: Readonly<AgentFaceProps>): React.ReactElement {
  const [missing, setMissing] = useState(false);
  const color = ROLE_COLORS[role];
  return (
    <span
      aria-hidden="true"
      className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-full border-2 text-base font-bold"
      style={{ color, borderColor: color, background: withAlpha(color, 0.15) }}
    >
      {missing ? (
        name.charAt(0).toUpperCase()
      ) : (
        <Image
          src={ROLE_PORTRAITS[role]}
          alt=""
          width={PORTRAIT_SIZE_PX}
          height={PORTRAIT_SIZE_PX}
          unoptimized
          className="h-full w-full object-cover"
          onError={() => setMissing(true)}
        />
      )}
    </span>
  );
}
