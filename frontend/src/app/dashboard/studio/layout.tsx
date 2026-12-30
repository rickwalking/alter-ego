import type { Metadata } from "next";
import { MetadataOnlyLayout, pageMetadata } from "@/lib/page-metadata";

/** Page title for a company's studio. */
export function generateMetadata(): Promise<Metadata> {
  return pageMetadata("studio");
}

export default MetadataOnlyLayout;
