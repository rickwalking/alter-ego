import type { SlideLinkProps } from "../types-holds";

/** Words in a notice that show a slide. */
export function SlideLink({
  children,
  onOpen,
}: Readonly<SlideLinkProps>): React.ReactElement {
  return (
    <button
      type="button"
      className="min-h-8 font-semibold text-neon-cyan underline underline-offset-4"
      onClick={onOpen}
    >
      {children}
    </button>
  );
}
