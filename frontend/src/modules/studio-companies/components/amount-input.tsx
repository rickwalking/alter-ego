"use client";

import { useTranslations } from "next-intl";
import { MOST_OF_A_LIMIT } from "../constants";
import type { AmountInputProps } from "../types";

const STEP_CLASS =
  "size-10 cursor-pointer text-lg text-text-primary hover:bg-[rgb(var(--rgb-fg)/0.08)] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-40 [@media(pointer:coarse)]:size-11";

function within(value: number): number {
  return Math.min(Math.max(value, 0), MOST_OF_A_LIMIT);
}

/** A number that can be typed or stepped, or no limit at all. */
export function AmountInput({
  id,
  label,
  value,
  first,
  onChange,
}: Readonly<AmountInputProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.limits");
  const isOpen = value === null;
  return (
    <div className="flex flex-col items-start gap-1.5 sm:items-end">
      {isOpen ? (
        <span className="flex h-10 items-center text-text-primary">
          {t("noLimit")}
        </span>
      ) : (
        <div className="flex overflow-hidden rounded-md border border-[rgb(var(--rgb-fg)/0.2)]">
          <button
            type="button"
            className={STEP_CLASS}
            aria-label={t("less", { label })}
            disabled={value === 0}
            onClick={() => onChange(within(value - 1))}
          >
            −
          </button>
          <input
            id={id}
            inputMode="numeric"
            aria-label={label}
            value={value}
            onChange={({ target }) =>
              onChange(within(Number(target.value.replace(/\D/g, ""))))
            }
            onFocus={({ target }) => target.select()}
            className="w-16 bg-transparent text-center font-semibold tabular-nums text-text-primary focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-neon-cyan"
          />
          <button
            type="button"
            className={STEP_CLASS}
            aria-label={t("more", { label })}
            disabled={value === MOST_OF_A_LIMIT}
            onClick={() => onChange(within(value + 1))}
          >
            +
          </button>
        </div>
      )}
      <button
        type="button"
        aria-label={t(isOpen ? "limitOf" : "openOf", { label })}
        onClick={() => onChange(isOpen ? first : null)}
        className="cursor-pointer text-xs text-text-muted underline underline-offset-4 hover:text-text-primary focus-visible:outline-2 focus-visible:outline-neon-cyan [@media(pointer:coarse)]:min-h-11"
      >
        {t(isOpen ? "limit" : "open")}
      </button>
    </div>
  );
}
