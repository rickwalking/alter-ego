import type { Metadata } from "next";
import {
  loadPolicy,
  PrivacyPolicy,
} from "@/app/(public)/(marketing)/privacy-policy";
import { getTranslations } from "next-intl/server";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { sharedPageMetadata } from "@/lib/page-metadata";

const POLICY_LOCALE = "pt";

/** Title, link preview and canonical URL of the Portuguese privacy policy. */
export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations({
    locale: POLICY_LOCALE,
    namespace: "privacy",
  });
  return sharedPageMetadata({
    key: "privacy",
    path: PUBLIC_ROUTE_PATHS.PRIVACY,
    description: t("data.closing"),
    locale: POLICY_LOCALE,
  });
}

/** The Portuguese privacy policy (`/privacidade`), server-rendered for crawlers. */
export default async function PrivacyPolicyPage(): Promise<React.ReactElement> {
  return <PrivacyPolicy {...await loadPolicy(POLICY_LOCALE)} />;
}
