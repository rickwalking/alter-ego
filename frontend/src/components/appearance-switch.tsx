"use client";

import { useTranslations } from "next-intl";
import { usePersonalDeployment } from "@/components/providers";
import { APPEARANCES } from "@/constants/theme";
import { chooseAppearance, useAppearance } from "@/lib/use-appearance";
import { cn } from "@/lib/utils";

/** Light, dark or as the device says. The personal studio has one look only. */
export function AppearanceSwitch(): React.ReactElement | null {
  const t = useTranslations("common.appearance");
  const personal = usePersonalDeployment();
  const current = useAppearance();
  if (personal) {
    return null;
  }
  return (
    <div
      role="group"
      aria-label={t("label")}
      className="flex rounded-md border border-border p-0.5"
    >
      {APPEARANCES.map((appearance) => (
        <button
          key={appearance}
          type="button"
          aria-pressed={appearance === current}
          onClick={() => chooseAppearance(appearance)}
          className={cn(
            "min-h-11 flex-1 cursor-pointer rounded px-2 text-xs transition-colors lg:min-h-7",
            appearance === current
              ? "bg-secondary font-semibold text-foreground"
              : "text-text-muted hover:text-foreground",
          )}
        >
          {t(appearance)}
        </button>
      ))}
    </div>
  );
}
