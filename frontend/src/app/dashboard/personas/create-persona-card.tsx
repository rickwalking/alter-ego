"use client";

import { useTranslations } from "next-intl";
import {
  BG_CARD,
  NEON_BORDER_DASHED,
  NEON_BORDER_DASHED_HOVER,
  NEON_BORDER_STRONG,
  NEON_HOVER_BG_CYAN,
} from "@/constants/neon";

export interface CreatePersonaCardProps {
  onCreate: () => void;
}

/** The dashed "create" tile at the end of the persona grid. */
export function CreatePersonaCard({
  onCreate,
}: Readonly<CreatePersonaCardProps>): React.ReactElement {
  const t = useTranslations("personas.createCard");
  return (
    <button
      type="button"
      onClick={onCreate}
      className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neon-cyan"
      style={{
        background: BG_CARD,
        border: `2px dashed ${NEON_BORDER_DASHED}`,
        borderRadius: 8,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 40,
        cursor: "pointer",
        transition: "all 0.25s",
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = NEON_BORDER_DASHED_HOVER;
        e.currentTarget.style.background = NEON_HOVER_BG_CYAN;
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = NEON_BORDER_STRONG;
        e.currentTarget.style.background = BG_CARD;
      }}
    >
      <span
        style={{
          display: "block",
          textAlign: "center",
          color: "rgb(var(--rgb-fg) / var(--alpha-muted))",
        }}
      >
        <svg
          width="32"
          height="32"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          style={{ margin: "0 auto 12px", display: "block", opacity: 0.4 }}
          aria-hidden="true"
        >
          <path d="M12 5v14" />
          <path d="M5 12h14" />
        </svg>
        <span
          style={{
            display: "block",
            fontSize: 14,
            color: "rgb(var(--rgb-fg) / var(--alpha-dim))",
            fontWeight: 600,
            margin: "0 0 4px",
          }}
        >
          {t("title")}
        </span>
        <span style={{ display: "block", fontSize: 12 }}>{t("body")}</span>
      </span>
    </button>
  );
}
