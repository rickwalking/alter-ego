import type { Metadata } from "next";
import {
  loadPolicy,
  PrivacyPolicy,
} from "@/app/(public)/(marketing)/privacy-policy";
import { pageMetadata } from "@/lib/page-metadata";

const POLICY_LOCALE = "pt";

/** Title and Open Graph tags of the Portuguese privacy policy. */
export async function generateMetadata(): Promise<Metadata> {
  return pageMetadata("privacy", undefined, POLICY_LOCALE);
}

/** The Portuguese privacy policy (`/privacidade`), server-rendered for crawlers. */
export default async function PrivacyPolicyPage(): Promise<React.ReactElement> {
  return <PrivacyPolicy {...await loadPolicy(POLICY_LOCALE)} />;
}
