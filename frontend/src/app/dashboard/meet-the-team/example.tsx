"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";

/** The texts of the example carousel. */
export function useExample(): ReturnType<typeof useTranslations> {
  return useTranslations("meetTheTeam.example");
}

/** What an agent hands over, with a line that says what it is. */
export function Example({
  title,
  children,
}: Readonly<{ title: string; children: React.ReactNode }>): React.ReactElement {
  const id = useId();
  return (
    <figure aria-labelledby={id} className="m-0 min-w-0">
      <figcaption id={id} className="mb-3 text-[13px] text-text-muted">
        {title}
      </figcaption>
      {children}
    </figure>
  );
}
