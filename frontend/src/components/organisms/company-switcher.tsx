"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonIcon } from "@/components/atoms/neon-icon";
import { useDeployment } from "@/components/providers";
import {
  NEON_BORDER_LIGHT,
  NEON_BORDER_SUBTLE,
  NEON_CYAN,
  TEXT,
  TEXT_MUTED,
} from "@/constants/neon";
import { openStudio } from "@/lib/company-choice";
import { useCompanyChoices } from "@/modules/business-profile";
import type { CompanyChoice } from "@/schemas/business-profile";

const ICON_CHEVRONS = "M7 9l5-5 5 5M7 15l5 5 5-5";
const KEY_ESCAPE = "Escape";
const ROW_CLASS =
  "flex w-full cursor-pointer items-center justify-between gap-2 rounded-md px-3 py-2 text-left text-[13px] [@media(pointer:coarse)]:min-h-11";

/** The companies to choose from. The first is the installation's own profile. */
function CompanyOptions({
  choices,
  current,
}: Readonly<{
  choices: readonly CompanyChoice[];
  current: CompanyChoice | undefined;
}>): React.ReactElement {
  const own = choices[0];
  return (
    <ul className="mt-1 flex flex-col gap-0.5">
      {choices.map((choice) => {
        const chosen = choice === current;
        return (
          <li key={choice.key}>
            <button
              type="button"
              aria-current={chosen}
              onClick={() => {
                if (!chosen) {
                  openStudio(choice === own ? null : choice.key);
                }
              }}
              className={ROW_CLASS}
              style={{
                color: chosen ? NEON_CYAN : TEXT_MUTED,
                fontWeight: chosen ? 600 : 500,
              }}
            >
              <span className="truncate">{choice.display_name}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

/** Why the list is empty, with a retry. */
function CompaniesUnavailable({
  onRetry,
}: Readonly<{ onRetry: () => void }>): React.ReactElement {
  const t = useTranslations("common.companySwitcher");
  return (
    <div className="px-3 py-2 text-[13px]" style={{ color: TEXT_MUTED }}>
      <p role="alert">{t("error")}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-1 cursor-pointer underline [@media(pointer:coarse)]:min-h-11"
        style={{ color: TEXT }}
      >
        {t("retry")}
      </button>
    </div>
  );
}

/**
 * Chooses the company the dashboard works as. It is a button that opens a list
 * of buttons, so nothing loads while the keyboard only walks through it.
 */
function CompanySwitcherControl(): React.ReactElement {
  const t = useTranslations("common.companySwitcher");
  const { company } = useDeployment();
  const { data: choices = [], isError, refetch } = useCompanyChoices();
  const [open, setOpen] = useState(false);
  const container = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const listId = useId();
  const current = company
    ? choices.find((choice) => choice.key === company)
    : choices[0];

  useEffect(() => {
    if (!open) {
      return;
    }
    const closeOutside = (event: MouseEvent): void => {
      if (!container.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", closeOutside);
    return () => document.removeEventListener("mousedown", closeOutside);
  }, [open]);

  return (
    <div
      ref={container}
      className="px-3 py-2"
      style={{ borderBottom: `1px solid ${NEON_BORDER_SUBTLE}` }}
      onKeyDown={(event) => {
        if (open && event.key === KEY_ESCAPE) {
          event.stopPropagation();
          setOpen(false);
          trigger.current?.focus();
        }
      }}
    >
      <button
        ref={trigger}
        type="button"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen(!open)}
        className={ROW_CLASS}
        style={{ border: `1px solid ${NEON_BORDER_LIGHT}`, color: TEXT }}
      >
        <span className="min-w-0">
          <span className="block text-[11px]" style={{ color: TEXT_MUTED }}>
            {t("label")}
          </span>
          <span className="block truncate font-semibold">
            {current?.display_name ??
              company ??
              t(isError ? "unavailable" : "loading")}
          </span>
        </span>
        <NeonIcon path={ICON_CHEVRONS} size={14} />
      </button>
      <div id={listId} hidden={!open}>
        {isError ? (
          <CompaniesUnavailable onRetry={() => void refetch()} />
        ) : (
          <CompanyOptions choices={choices} current={current} />
        )}
      </div>
    </div>
  );
}

/** The switcher, for an administrator of an installation that serves companies. */
export function CompanySwitcher({
  isAdmin,
}: Readonly<{ isAdmin: boolean }>): React.ReactElement | null {
  const { switchable } = useDeployment();
  return switchable && isAdmin ? <CompanySwitcherControl /> : null;
}
