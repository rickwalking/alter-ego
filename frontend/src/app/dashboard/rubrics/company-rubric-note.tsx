import { useTranslations } from "next-intl";

/** What a rubric of a company does not change: the rules, and earlier carousels. */
export function CompanyRubricNote({
  changing = false,
}: Readonly<{ changing?: boolean }>): React.ReactElement {
  const t = useTranslations("rubrics.company");
  return (
    <div
      role="note"
      className="mb-6 flex max-w-3xl flex-col gap-2 text-sm text-text-muted"
    >
      {changing ? <p>{t("earlier")}</p> : null}
      <p>{t("rules")}</p>
    </div>
  );
}
