import Link from "next/link";
import { useTranslations } from "next-intl";
import { neonButtonVariants } from "@/components/atoms/neon-button";
import { ADMIN_COMPANIES_PATH } from "@/constants/admin-companies";
import { useShownDay } from "../lib/show";
import type { CompanyRowProps } from "../types";
import { Usage } from "./usage";

/** The columns of the list; a phone shows them two by two under the name. */
export const COMPANY_ROW_CLASS =
  "grid grid-cols-2 items-center gap-x-6 gap-y-4 border-t border-[rgb(var(--rgb-fg)/0.1)] py-5 text-sm lg:grid-cols-[minmax(200px,1.4fr)_repeat(3,minmax(110px,1fr))_7rem]";

/** The colors of the company's slides, two by two. */
export function PaletteMark({
  palette,
}: Readonly<{ palette: readonly string[] }>): React.ReactElement {
  return (
    <span
      aria-hidden="true"
      className="grid size-9 shrink-0 grid-cols-2 overflow-hidden rounded-md bg-[rgb(var(--rgb-fg)/0.08)]"
    >
      {palette.map((color) => (
        <span key={color} style={{ background: color }} />
      ))}
    </span>
  );
}

/** Who the row is about: the company with its people, or all of them. */
function Who({
  company,
  together = false,
}: Readonly<CompanyRowProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  const day = useShownDay();
  if (together) {
    return <strong className="font-semibold">{t("together")}</strong>;
  }
  const { name, people, since, palette, limits } = company;
  return (
    <div className="flex min-w-0 items-center gap-3">
      <PaletteMark palette={palette} />
      <div className="min-w-0">
        <strong className="block font-semibold break-words">{name}</strong>
        <span className="text-xs text-text-muted">
          {since
            ? t("peopleSince", { count: people, day: day(since) })
            : t("people", { count: people })}
        </span>
        {limits.paused && (
          <span className="mt-1 block text-xs font-medium text-neon-amber">
            {t("paused")}
          </span>
        )}
      </div>
    </div>
  );
}

/** One company, or the ceiling of all: what it used today and may use. */
export function CompanyRow({
  company,
  together = false,
}: Readonly<CompanyRowProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.list");
  const { limits, used } = company;
  const name = together ? t("together") : company.name;
  return (
    <li className={COMPANY_ROW_CLASS}>
      <div className="col-span-2 lg:col-span-1">
        <Who company={company} together={together} />
      </div>
      <Usage
        label={t("carousels")}
        used={used.carousels}
        limit={limits.carousels_per_day}
      />
      <Usage
        label={t("images")}
        used={used.images}
        limit={limits.images_per_day}
      />
      <Usage
        label={t("requests")}
        used={used.requests}
        limit={limits.requests_per_day}
      />
      <Link
        href={`${ADMIN_COMPANIES_PATH}/${company.key}`}
        aria-label={t("limitsOf", { name })}
        className={neonButtonVariants({
          variant: "outline",
          className: "[@media(pointer:coarse)]:min-h-11",
        })}
      >
        {t("limits")}
      </Link>
    </li>
  );
}
