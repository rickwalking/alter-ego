import type { InlineTextProps } from "../types";
import { inlineParts } from "../lib/inline-text";

/** A text with its bold parts drawn bold. */
export function InlineText({
  text,
}: Readonly<InlineTextProps>): React.ReactElement {
  return (
    <>
      {inlineParts(text).map((part, position) =>
        position % 2 === 0 ? part : <strong key={position}>{part}</strong>,
      )}
    </>
  );
}
