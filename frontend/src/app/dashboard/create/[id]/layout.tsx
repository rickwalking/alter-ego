import type { ReactNode } from "react";

import { NextIntlClientProvider } from "next-intl";

import { DeploymentProvider } from "@/components/providers";
import { API_ENDPOINTS } from "@/constants/api";
import { loadMessages } from "@/i18n/request";
import { getRequestLocale } from "@/i18n/request-locale";
import { otherStudioOf } from "@/lib/carousel-company";
import { notFoundUnlessOwnerResource } from "@/lib/owner-resource";

/**
 * An unknown or malformed carousel id answers the not-found page (HTTP 404). A
 * carousel of another company than the chosen one keeps its own company's text
 * and rules on screen.
 */
export default async function CreateProjectLayout({
  children,
  params,
}: Readonly<{
  children: ReactNode;
  params: Promise<{ id: string }>;
}>): Promise<ReactNode> {
  const { id } = await params;
  await notFoundUnlessOwnerResource(id, API_ENDPOINTS.CAROUSEL_BY_ID);
  const studio = await otherStudioOf(id);
  if (!studio) {
    return children;
  }
  const personal = studio.company === null;
  return (
    <NextIntlClientProvider
      messages={await loadMessages(await getRequestLocale(), personal)}
    >
      <DeploymentProvider personal={personal} company={studio.company}>
        {children}
      </DeploymentProvider>
    </NextIntlClientProvider>
  );
}
