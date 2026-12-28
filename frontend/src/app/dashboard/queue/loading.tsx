import { useTranslations } from "next-intl";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { QueueSkeleton } from "./queue-skeleton";

export default function QueueLoading(): React.ReactElement {
  const t = useTranslations("workflow.queue");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("title")}
      className="mx-auto max-w-[960px] p-6"
    >
      <QueueSkeleton />
    </StudioPageLoading>
  );
}
