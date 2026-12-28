import { useTranslations } from "next-intl";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { PersonasSkeleton } from "./personas-skeleton";

export default function PersonasLoading(): React.ReactElement {
  const t = useTranslations("personas.page");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("breadcrumb")}
      className="page-content px-4 py-6 md:px-8"
    >
      <PersonasSkeleton />
    </StudioPageLoading>
  );
}
