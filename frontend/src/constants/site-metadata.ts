import type { SupportedLocale } from "@/i18n/config";

/** The title of a page without its own: the chat, which is Alter Ego. */
export const SITE_TITLE = "Pedro Marins · Alter Ego";

/** The image of a shared link (`public/`), with the homepage's headline in each language. */
export const LINK_PREVIEW_IMAGES: Record<SupportedLocale, string> = {
  en: "/link-preview-en.png",
  pt: "/link-preview-pt.png",
};
export const LINK_PREVIEW_SIZE = { width: 1200, height: 630 } as const;

/** The languages as Open Graph names them. */
export const OG_LOCALES: Record<SupportedLocale, string> = {
  en: "en_US",
  pt: "pt_BR",
};

/** The tab and home screen icons of the personal site (`public/`). */
export const SITE_ICONS = {
  icon: [
    { url: "/favicon.ico", sizes: "48x48" },
    { url: "/icon.svg", type: "image/svg+xml" },
  ],
  apple: "/apple-touch-icon.png",
};
/** A company's studio shows no personal mark. */
export const COMPANY_ICONS = {
  icon: { url: "/company-icon.svg", type: "image/svg+xml" },
};
