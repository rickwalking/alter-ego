"use client";

import { useTranslations } from "next-intl";
import { useAgentName } from "@/modules/studio-team";

const DESIGNER = "design";

/** Another picture is asked for in the editor. */
export function OtherPicture(): React.JSX.Element {
  const t = useTranslations("create.slidesStep");
  const agentName = useAgentName();
  return (
    <p className="text-text-muted">
      {t("otherPicture", { name: agentName(DESIGNER) ?? t("designer") })}
    </p>
  );
}
