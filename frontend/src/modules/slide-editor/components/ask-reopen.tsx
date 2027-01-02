import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { AskReopenProps } from "../types";

/** An approved slide takes no change, so it is offered to reopen it before asking. */
export function AskReopen({
  name,
  onReopen,
}: Readonly<AskReopenProps>): React.ReactElement {
  const t = useTranslations("slideEditor.ask");
  return (
    <>
      <p className="text-sm text-text-muted">{t("approved", { name })}</p>
      <NeonButton variant="outline" className="h-11 lg:h-9" onClick={onReopen}>
        {t("reopen")}
      </NeonButton>
    </>
  );
}
