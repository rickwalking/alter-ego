import { useTranslations } from "next-intl";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { AnalyticsSkeleton } from "./analytics-skeleton";

export default function AnalyticsLoading(): React.ReactElement {
  const t = useTranslations("dashboard.analytics");
  return (
    <StudioPageLoading title={t("title")} breadcrumb={t("breadcrumb")}>
      <AnalyticsSkeleton />
    </StudioPageLoading>
  );
}
