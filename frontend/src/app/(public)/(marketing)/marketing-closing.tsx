import Link from "next/link";
import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";

/** The last call to book, for visitors who read to the end. */
export function MarketingClosing({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <MarketingSection title={t("closing.title")} intro={t("closing.text")}>
      <Link href={PUBLIC_ROUTE_PATHS.BOOK} className="landing-cta-primary">
        {t("bookCall")}
      </Link>
    </MarketingSection>
  );
}
