"use client";

import { Fragment } from "react";
import { usePersonalDeployment } from "@/components/providers";
import { splitEmphasis } from "@/modules/editorial/workspace/lib/presentation-emphasis";

/**
 * Slide copy to read: a company's reviewer sees the emphasis in bold instead of
 * its marks. The personal studio shows the text as it is stored.
 */
export function EmphasizedText({
  text,
}: Readonly<{ text: string }>): React.ReactElement {
  if (usePersonalDeployment()) {
    return <>{text}</>;
  }
  return (
    <>
      {splitEmphasis(text).map(({ text: part, strong, start }) =>
        strong ? (
          <strong key={start}>{part}</strong>
        ) : (
          <Fragment key={start}>{part}</Fragment>
        ),
      )}
    </>
  );
}
