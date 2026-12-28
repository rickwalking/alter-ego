import { useTranslations } from "next-intl";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { RubricsSkeleton } from "./rubrics-skeleton";

export default function RubricsLoading(): React.ReactElement {
  const t = useTranslations("rubrics.page");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("breadcrumb")}
      className="page-content px-4 py-6 sm:px-8"
    >
      <RubricsSkeleton />
    </StudioPageLoading>
  );
}
