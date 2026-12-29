import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations } from "next-intl/server";
import { getRequestLocale } from "@/i18n/request-locale";
import "./globals.css";
import { DeploymentProvider, QueryProvider } from "@/components/providers";
import { VercelInsights } from "@/components/vercel-insights";
import { SITE_URL } from "@/constants/api";
import { NEUTRAL_THEME } from "@/constants/theme";
import { servedCompanies } from "@/lib/deployment";
import { getRequestAppearance } from "@/lib/request-appearance";
import { siteDescription } from "@/lib/page-metadata";
import { getStudioCompany, isPersonalPage } from "@/lib/studio-company";
import {
  COMPANY_ICONS,
  SITE_ICONS,
  SITE_TITLE,
} from "@/constants/site-metadata";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

/** Pictures of a shared link are loaded by other servers: full addresses. */
const PERSONAL_METADATA = {
  metadataBase: new URL(SITE_URL),
  referrer: "no-referrer",
  title: SITE_TITLE,
  icons: SITE_ICONS,
  keywords: [
    "AI",
    "Blog",
    "Tech",
    "Software Engineering",
    "Next.js",
    "React",
    "Neon Shell",
  ],
  authors: [{ name: "Pedro Marins" }],
} satisfies Metadata;

/** A company's studio is a private tool: neutral title, never indexed. */
export async function generateMetadata(): Promise<Metadata> {
  if (await isPersonalPage()) {
    const description = await siteDescription();
    return {
      ...PERSONAL_METADATA,
      description,
      openGraph: { title: SITE_TITLE, description, type: "website" },
    };
  }
  const t = await getTranslations("common");
  return {
    referrer: "no-referrer",
    title: t("appName"),
    description: t("tagline"),
    robots: { index: false, follow: false },
    icons: COMPANY_ICONS,
  };
}

/**
 * Root layout. The personal app is dark-mode only: Tailwind's ``dark:`` variant resolves
 * against the ``.dark`` class on ``<html>``, so setting it once here keeps every
 * dark-styled rule active without a toggle or provider. A company's studio
 * takes the neutral theme of `globals.css` instead, light or dark as the person chose.
 */
export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const messages = await getMessages();
  const locale = await getRequestLocale();
  const personal = await isPersonalPage();
  const company = await getStudioCompany();
  const appearance = await getRequestAppearance();

  return (
    <html
      lang={locale}
      className={personal ? "dark" : undefined}
      data-theme={personal ? undefined : NEUTRAL_THEME}
      data-appearance={personal ? undefined : appearance}
      suppressHydrationWarning
    >
      <body
        className={`${inter.variable} font-sans antialiased`}
        suppressHydrationWarning
      >
        <NextIntlClientProvider messages={messages}>
          <DeploymentProvider
            personal={personal}
            company={company}
            switchable={servedCompanies().length > 0}
            appearance={appearance}
          >
            <QueryProvider>{children}</QueryProvider>
          </DeploymentProvider>
        </NextIntlClientProvider>
        <VercelInsights />
      </body>
    </html>
  );
}
