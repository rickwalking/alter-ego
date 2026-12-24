import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { NextIntlClientProvider } from "next-intl";
import { getMessages, getTranslations } from "next-intl/server";
import { getRequestLocale } from "@/i18n/request-locale";
import "./globals.css";
import { DeploymentProvider, QueryProvider } from "@/components/providers";
import { VercelInsights } from "@/components/vercel-insights";
import { NEUTRAL_THEME } from "@/constants/theme";
import { isPersonalDeployment } from "@/lib/deployment";
import {
  COMPANY_ICONS,
  SITE_DESCRIPTION,
  SITE_ICONS,
  SITE_TITLE,
} from "@/constants/site-metadata";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

const PERSONAL_METADATA: Metadata = {
  referrer: "no-referrer",
  title: SITE_TITLE,
  description: SITE_DESCRIPTION,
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
  openGraph: {
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    type: "website",
  },
};

/** A company deployment is a private tool: neutral title, never indexed. */
export async function generateMetadata(): Promise<Metadata> {
  if (isPersonalDeployment()) {
    return PERSONAL_METADATA;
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
 * dark-styled rule active without a toggle or provider. A company deployment
 * is light and takes the neutral theme of `globals.css` instead.
 */
export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const messages = await getMessages();
  const locale = await getRequestLocale();
  const personal = isPersonalDeployment();

  return (
    <html
      lang={locale}
      className={personal ? "dark" : undefined}
      data-theme={personal ? undefined : NEUTRAL_THEME}
      suppressHydrationWarning
    >
      <body
        className={`${inter.variable} font-sans antialiased`}
        suppressHydrationWarning
      >
        <NextIntlClientProvider messages={messages}>
          <DeploymentProvider personal={personal}>
            <QueryProvider>{children}</QueryProvider>
          </DeploymentProvider>
        </NextIntlClientProvider>
        <VercelInsights />
      </body>
    </html>
  );
}
