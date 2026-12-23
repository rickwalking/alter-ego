import { PRICE_CURRENCY, type Service } from "@/constants/service-catalog";
import { formatLocaleCurrency, toSupportedLocale } from "@/lib/locale-format";

/** A translator of the `services` messages. */
type ServicesTranslator = (
  key:
    | "price.agreed"
    | "price.fixed"
    | "price.from"
    | "price.upToHours"
    | "unit.assessment"
    | "unit.sprint"
    | "unit.month",
  values?: Record<string, string | number>,
) => string;

/** The published price as text: amount, unit, and fixed or starting price. */
export function servicePriceText(
  t: ServicesTranslator,
  { price }: Service,
  locale: string,
): string {
  if (!price) {
    return t("price.agreed");
  }
  const language = toSupportedLocale(locale);
  const text = t(`price.${price.type}`, {
    amount: formatLocaleCurrency(
      price.amount[language],
      PRICE_CURRENCY[language],
      language,
    ),
    unit: t(`unit.${price.unit}`),
  });
  return price.maxHours === null
    ? text
    : t("price.upToHours", { price: text, hours: price.maxHours });
}
