import { useTranslations } from "next-intl";
import { PALETTE_ID, PICKER_START } from "../look-constants";
import type { ColorFieldProps } from "../types-look";

/** A colour of the look; one the person chose can go back to the template's. */
export function ColorField({
  label,
  value,
  onChange,
  onClear,
}: Readonly<ColorFieldProps>): React.ReactElement {
  const t = useTranslations("slideEditor.look");
  return (
    <div className="flex min-h-11 items-center gap-3 text-sm lg:min-h-9">
      <label className="flex flex-1 items-center justify-between gap-3">
        {label}
        <input
          type="color"
          list={PALETTE_ID}
          value={value ?? PICKER_START}
          onChange={(event) => onChange(event.target.value)}
          className="h-11 w-12 shrink-0 cursor-pointer rounded-md border border-[var(--color-neon-card-border)] bg-transparent p-1 lg:h-9 focus-visible:outline-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-50"
        />
      </label>
      {onClear && value !== null ? (
        <button
          type="button"
          aria-label={t("clearColorOf", { label })}
          className="min-h-11 text-neon-cyan underline underline-offset-4 disabled:opacity-50 lg:min-h-8"
          onClick={onClear}
        >
          {t("clearColor")}
        </button>
      ) : null}
      {onClear && value === null ? (
        <span className="text-text-muted">{t("templateColor")}</span>
      ) : null}
    </div>
  );
}
