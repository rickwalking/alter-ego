import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { HomeView, loadHome } from "@/app/(public)/(marketing)/home-view";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { sharedPageMetadata } from "@/lib/page-metadata";

/** Title, link preview and canonical URL of the homepage. */
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("home");
  return sharedPageMetadata({
    key: "home",
    path: PUBLIC_ROUTE_PATHS.HOME,
    description: t("hero.subtitle"),
  });
}

/** The homepage. It renders without the latest posts when the backend is down. */
export default async function HomePage(): Promise<React.ReactElement> {
  return <HomeView {...await loadHome()} />;
}
