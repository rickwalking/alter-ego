import type { Metadata } from "next";
import {
  loadPolicy,
  PrivacyPolicy,
} from "@/app/(public)/(marketing)/privacy-policy";
import { pageMetadata } from "@/lib/page-metadata";

const POLICY_LOCALE = "en";

/** Title and Open Graph tags of the English privacy policy. */
export async function generateMetadata(): Promise<Metadata> {
  return pageMetadata("privacy", undefined, POLICY_LOCALE);
}

/** The English privacy policy (`/privacy`), server-rendered for crawlers. */
export default async function PrivacyPolicyPage(): Promise<React.ReactElement> {
  return <PrivacyPolicy {...await loadPolicy(POLICY_LOCALE)} />;
}
