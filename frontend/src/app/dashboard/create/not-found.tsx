import type { Metadata } from "next";
import Link from "next/link";
import { useTranslations } from "next-intl";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { pageMetadata } from "@/lib/page-metadata";

/** Page title of a carousel that does not exist. */
export function generateMetadata(): Promise<Metadata> {
  return pageMetadata("carouselNotFound");
}

/** A carousel that does not exist, said inside the studio with a way on. */
export default function CarouselNotFound(): React.ReactElement {
  const t = useTranslations("notFound.carousel");
  return (
    <div className="m-auto max-w-md p-6 text-center text-text-primary">
      <h1 className="text-xl font-semibold">{t("title")}</h1>
      <p className="mt-2 text-text-muted">{t("description")}</p>
      <Link
        href={DASHBOARD_ROUTES.WORKFLOW}
        className="mt-4 inline-flex min-h-11 items-center text-neon-cyan underline underline-offset-4"
      >
        {t("back")}
      </Link>
    </div>
  );
}
