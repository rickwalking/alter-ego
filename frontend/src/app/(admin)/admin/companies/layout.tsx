import type { Metadata } from "next";
import { MetadataOnlyLayout, pageMetadata } from "@/lib/page-metadata";

/** Page title for the companies. */
export function generateMetadata(): Promise<Metadata> {
  return pageMetadata("companies");
}

export default MetadataOnlyLayout;
