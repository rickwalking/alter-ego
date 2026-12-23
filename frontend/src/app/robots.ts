import type { MetadataRoute } from "next";
import { SITE_URL } from "@/constants/api";
import { isPersonalDeployment } from "@/lib/deployment";

/** Read per request: the deployment is only known at run time. */
export const dynamic = "force-dynamic";

export default function robots(): MetadataRoute.Robots {
  if (!isPersonalDeployment()) {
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
