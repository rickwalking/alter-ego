import Link from "next/link";
import { NEON_CARD_BORDER, NEON_CYAN } from "@/constants/neon";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { SERVICE_CATALOG, UNSURE } from "@/constants/service-catalog";
import { servicePriceText } from "@/lib/service-price";
import type { ServiceCardProps, ServicePickerProps } from "./types";

const PICKER_TITLE_ID = "service-picker-title";

/** One service. Its link covers the whole card. */
function ServiceCard({
  name,
  summary,
  price,
  href,
  selectedLabel,
}: Readonly<ServiceCardProps>): React.ReactElement {
  const selected = selectedLabel !== null;
  return (
    <li
      className="relative flex min-w-0 flex-col gap-2 rounded-lg border bg-bg-card p-5 last:md:col-span-2"
      style={{ borderColor: selected ? NEON_CYAN : NEON_CARD_BORDER }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          href={href}
          scroll={false}
          aria-current={selected ? "true" : undefined}
          className="text-lg font-bold text-text-primary no-underline after:absolute after:inset-0"
        >
          {name}
        </Link>
        {selected ? (
          <span className="rounded bg-neon-cyan-dim px-2 py-0.5 text-xs font-semibold text-neon-cyan">
            {selectedLabel}
          </span>
        ) : null}
      </div>
      {price ? <p className="font-semibold text-neon-cyan">{price}</p> : null}
      <p className="text-sm leading-relaxed text-text-muted">{summary}</p>
    </li>
  );
}

/** The services as plain links, so choosing one needs no JavaScript. */
export function ServicePicker({
  t,
  services,
  choice,
  locale,
}: Readonly<ServicePickerProps>): React.ReactElement {
  const selectedLabel = (id: string): string | null =>
    id === choice ? t("selected") : null;
  return (
    <section className="mt-12">
      <h2 id={PICKER_TITLE_ID} className="text-2xl font-bold text-text-primary">
        {t("pickerTitle")}
      </h2>
      <p className="mt-2 text-text-muted">{t("pickerHint")}</p>
      <ul
        aria-labelledby={PICKER_TITLE_ID}
        className="mt-6 grid list-none grid-cols-1 gap-4 p-0 md:grid-cols-2"
      >
        {SERVICE_CATALOG.map((service) => (
          <ServiceCard
            key={service.id}
            name={services(`items.${service.id}.name`)}
            summary={services(`items.${service.id}.summary`)}
            price={servicePriceText(services, service, locale)}
            href={service.bookingPath}
            selectedLabel={selectedLabel(service.id)}
          />
        ))}
        <ServiceCard
          name={services("items.unsure.name")}
          summary={services("items.unsure.summary")}
          price={null}
          href={PUBLIC_ROUTE_PATHS.BOOK}
          selectedLabel={selectedLabel(UNSURE)}
        />
      </ul>
      <p className="mt-4 text-sm text-text-muted">{t("currencyNote")}</p>
    </section>
  );
}
