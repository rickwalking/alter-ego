"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { COLOR_PAIRS } from "../constants";
import type { ColorFieldProps } from "../types";

const COLOR_NAMES = ["main", "accent"] as const;

/** Ready pairs of colors, or the two of the person's own brand. */
export function ColorField({
  colors,
  onChange,
}: Readonly<ColorFieldProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.setup.colors");
  const id = useId();
  return (
    <fieldset>
      <legend className="text-sm font-medium text-text-primary">
        {t("label")}
      </legend>
      <div className="mt-3 flex flex-wrap gap-2.5">
        {COLOR_PAIRS.map((pair, index) => {
          const chosen =
            pair.main === colors.main && pair.accent === colors.accent;
          return (
            <button
              key={pair.main}
              type="button"
              aria-pressed={chosen}
              aria-label={t("pair", { number: index + 1 })}
              onClick={() => onChange(pair)}
              className="cursor-pointer rounded-xl p-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan aria-pressed:bg-neon-cyan"
            >
              <span
                aria-hidden="true"
                className="flex size-14 overflow-hidden rounded-lg"
              >
                <span className="flex-1" style={{ background: pair.accent }} />
                <span className="flex-1" style={{ background: pair.main }} />
              </span>
            </button>
          );
        })}
      </div>
      <p className="mt-3 text-sm text-text-muted">{t("own")}</p>
      <div className="mt-2 flex flex-wrap gap-5">
        {COLOR_NAMES.map((name) => (
          <label
            key={name}
            htmlFor={`${id}-${name}`}
            className="flex items-center gap-2.5 text-sm text-text-primary"
          >
            <input
              id={`${id}-${name}`}
              type="color"
              value={colors[name]}
              onChange={({ target }) =>
                onChange({ ...colors, [name]: target.value })
              }
              className="size-11 cursor-pointer rounded-md border border-[rgb(var(--rgb-fg)/0.3)] bg-transparent p-1"
            />
            {t(name)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
