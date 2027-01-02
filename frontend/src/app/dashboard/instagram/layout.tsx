import type { Metadata } from "next";
import { MetadataOnlyLayout, pageMetadata } from "@/lib/page-metadata";

/** Page title for the Instagram of a company. */
export function generateMetadata(): Promise<Metadata> {
  return pageMetadata("instagram");
}

export default MetadataOnlyLayout;
