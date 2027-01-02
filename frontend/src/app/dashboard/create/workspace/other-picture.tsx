"use client";

import { useTranslations } from "next-intl";
import { useAgentName } from "@/modules/studio-team";

const DESIGNER = "design";

function useDesigner(): string {
  const t = useTranslations("create.slidesStep");
  return useAgentName()(DESIGNER) ?? t("designer");
}

/** Another picture is asked for in the editor. */
export function OtherPicture(): React.JSX.Element {
  const t = useTranslations("create.slidesStep");
  return (
    <p className="text-text-muted">
      {t("otherPicture", { name: useDesigner() })}
    </p>
  );
}

/** The designer draws pictures only; a person changes the layout in the editor. */
export function LayoutLine(): React.JSX.Element {
  const t = useTranslations("create.slidesStep");
  return (
    <p className="text-text-muted">{t("layout", { name: useDesigner() })}</p>
  );
}
