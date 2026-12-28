import { useTranslations } from "next-intl";
import { StudioPageLoading } from "@/components/organisms/studio-page-loading";
import { PalettesSkeleton } from "./palettes-skeleton";

export default function PalettesLoading(): React.ReactElement {
  const t = useTranslations("palettes");
  return (
    <StudioPageLoading
      title={t("title")}
      breadcrumb={t("breadcrumb")}
      className="page-content px-4 py-6 md:px-8"
    >
      <PalettesSkeleton />
    </StudioPageLoading>
  );
}
