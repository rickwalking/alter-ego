import { useLocale } from "next-intl";

const DAY_AND_MONTH: Intl.DateTimeFormatOptions = {
  day: "numeric",
  month: "long",
};

/** "24 de dezembro", in the language of the page. */
export function useShownDay(): (moment: string) => string {
  const locale = useLocale();
  return (moment) =>
    new Intl.DateTimeFormat(locale, DAY_AND_MONTH).format(new Date(moment));
}
