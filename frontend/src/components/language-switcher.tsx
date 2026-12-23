"use client";

import { useState, useEffect } from "react";
import { useTranslations } from "next-intl";
import { NEON_CYAN, TEXT_DIM, TEXT_MUTED } from "@/constants/neon";
import { withoutLanguageParam } from "@/i18n/language-link";
import { LOCALE_COOKIE, LOCALE_COOKIE_MAX_AGE } from "@/i18n/locale";

type LanguageSwitcherVariant = "default" | "neon";

interface LanguageSwitcherProps {
  currentLocale: string;
  variant?: LanguageSwitcherVariant;
}

/**
 * Remembers the chosen language and reloads. A `?lang=` that chose the interface
 * language is dropped first, or it would win over the new choice.
 */
export function LanguageSwitcher({
  currentLocale,
  variant = "default",
}: Readonly<LanguageSwitcherProps>) {
  const t = useTranslations("blog.languageSwitch");
  const [locale, setLocale] = useState(currentLocale);

  useEffect(() => {
    setLocale(currentLocale);
  }, [currentLocale]);

  const handleSwitch = (newLocale: string) => {
    if (newLocale === locale) return;

    document.cookie = `${LOCALE_COOKIE}=${newLocale}; path=/; max-age=${LOCALE_COOKIE_MAX_AGE}; SameSite=Lax`;
    const address = withoutLanguageParam(new URL(window.location.href));
    if (address) {
      window.history.replaceState(window.history.state, "", address);
    }
    window.location.reload();
  };

  if (variant === "neon") {
    const buttonBase: React.CSSProperties = {
      fontFamily: "var(--font-code)",
      fontSize: "12px",
      fontWeight: 500,
      padding: "2px 6px",
      borderRadius: "4px",
      border: "none",
      background: "transparent",
      cursor: "pointer",
      transition: "all 0.2s",
    };

    return (
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "4px",
        }}
        aria-label={t("label")}
        suppressHydrationWarning
      >
        <button
          type="button"
          onClick={() => handleSwitch("en")}
          style={{
            ...buttonBase,
            color: locale === "en" ? NEON_CYAN : TEXT_MUTED,
          }}
          aria-pressed={locale === "en"}
        >
          {t("en")}
        </button>
        <span style={{ color: TEXT_DIM, fontSize: "10px" }}>|</span>
        <button
          type="button"
          onClick={() => handleSwitch("pt")}
          style={{
            ...buttonBase,
            color: locale === "pt" ? NEON_CYAN : TEXT_MUTED,
          }}
          aria-pressed={locale === "pt"}
        >
          {t("pt")}
        </button>
      </div>
    );
  }

  return (
    <div
      className="flex items-center gap-1"
      aria-label={t("label")}
      suppressHydrationWarning
    >
      <button
        type="button"
        onClick={() => handleSwitch("pt")}
        className={`rounded px-2 py-1 text-xs font-bold uppercase tracking-wide transition-all ${
          locale === "pt"
            ? "bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30"
            : "text-[var(--color-muted-foreground)] border border-[var(--color-border)] hover:text-[var(--color-primary)]"
        }`}
        aria-pressed={locale === "pt"}
      >
        {t("pt")}
      </button>
      <button
        type="button"
        onClick={() => handleSwitch("en")}
        className={`rounded px-2 py-1 text-xs font-bold uppercase tracking-wide transition-all ${
          locale === "en"
            ? "bg-[var(--color-primary)]/20 text-[var(--color-primary)] border border-[var(--color-primary)]/30"
            : "text-[var(--color-muted-foreground)] border border-[var(--color-border)] hover:text-[var(--color-primary)]"
        }`}
        aria-pressed={locale === "en"}
      >
        {t("en")}
      </button>
    </div>
  );
}
