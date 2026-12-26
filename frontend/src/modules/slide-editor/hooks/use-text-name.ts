import { useTranslations } from "next-intl";
import { useCallback } from "react";
import { textName } from "../lib/text-names";

/** Names a text of a slide by its path. */
export function useTextName(): (path: string) => string {
  const t = useTranslations("slideEditor.texts");
  return useCallback(
    (path) => {
      const { key, number } = textName(path);
      return t(key, { number });
    },
    [t],
  );
}
