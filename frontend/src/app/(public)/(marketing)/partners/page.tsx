import type { Metadata } from "next";
import { pageMetadata } from "@/lib/page-metadata";
import { PartnersView, loadPartners } from "./partners-view";

/** Title and Open Graph tags of the partner page. */
export async function generateMetadata(): Promise<Metadata> {
  return pageMetadata("partners");
}

/**
 * The page for agencies (`/partners`): how a first engagement works, the terms
 * and a sample deliverable. It is rendered on the server without a backend call.
 */
export default async function PartnersPage(): Promise<React.ReactElement> {
  return <PartnersView {...await loadPartners()} />;
}
