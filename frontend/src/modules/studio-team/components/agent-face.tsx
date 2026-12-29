"use client";

import Image from "next/image";
import { useState } from "react";
import { withAlpha } from "@/constants/neon";
import { cn } from "@/lib/utils";
import { PORTRAIT_SIZE_PX, ROLE_COLORS, ROLE_PORTRAITS } from "../constants";
import type { AgentFaceProps } from "../types";

const SIZES = {
  small: "h-6 w-6 border text-[11px]",
  medium: "h-12 w-12 border-2 text-base",
  large: "h-14 w-14 border-2 text-base",
  portrait: "h-20 w-20 border-2 text-3xl",
} as const;

/** The portrait of a member's role, or the first letter of the name without it. */
export function AgentFace({
  role,
  name,
  size = "medium",
  working = false,
}: Readonly<AgentFaceProps>): React.ReactElement {
  const [missing, setMissing] = useState(false);
  const color = ROLE_COLORS[role];
  return (
    <span aria-hidden="true" className="relative shrink-0 self-start">
      {working ? (
        <span
          data-testid="working-ring"
          className="absolute -inset-1 rounded-full border-2 opacity-60 motion-safe:animate-pulse"
          style={{ borderColor: color }}
        />
      ) : null}
      <span
        className={cn(
          "relative flex items-center justify-center overflow-hidden rounded-full font-bold",
          SIZES[size],
        )}
        style={{
          color,
          borderColor: color,
          background: withAlpha(color, 0.15),
        }}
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
    </span>
  );
}
