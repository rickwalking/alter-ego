import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { sharedPageMetadata } from "@/lib/page-metadata";
import { PartnersView, loadPartners } from "./partners-view";

/** Title, link preview and canonical URL of the partner page. */
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("partners");
  return sharedPageMetadata({
    key: "partners",
    path: PUBLIC_ROUTE_PATHS.PARTNERS,
    description: t("intro"),
  });
}

/**
 * The page for agencies (`/partners`): how a first engagement works, the terms
 * and a sample deliverable. It is rendered on the server without a backend call.
 */
export default async function PartnersPage(): Promise<React.ReactElement> {
  return <PartnersView {...await loadPartners()} />;
}
