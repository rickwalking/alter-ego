"use client";

import { useTranslations } from "next-intl";
import { AgentFace, useAgentName } from "@/modules/studio-team";

interface SideHeadingProps {
  title: "reviewed" | "approved" | "ready";
  line: string;
}

/** The reviewer with how the carousel stands. */
export function SideHeading({
  title,
  line,
}: Readonly<SideHeadingProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.heading");
  const name = useAgentName()("review");
  const nameless = title === "reviewed" && !name;
  return (
    <div className="mb-3 flex items-center gap-3.5">
      <AgentFace role="review" name={name ?? t("reviewer")} size="large" />
      <div>
        <h2 className="text-[17px] font-semibold">
          {nameless ? t("reviewDone") : t(title, { name: name ?? "" })}
        </h2>
        <p className="text-sm text-text-muted" role="status">
          {line}
        </p>
      </div>
    </div>
  );
}
