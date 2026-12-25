import type { MetadataRoute } from "next";
import { SITE_URL } from "@/constants/api";
import { isPersonalPage } from "@/lib/studio-company";

/** Read per request: the deployment and the address are only known at run time. */
export const dynamic = "force-dynamic";

export default async function robots(): Promise<MetadataRoute.Robots> {
  if (!(await isPersonalPage())) {
    return { rules: { userAgent: "*", disallow: "/" } };
  }
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: "/api/",
    },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
