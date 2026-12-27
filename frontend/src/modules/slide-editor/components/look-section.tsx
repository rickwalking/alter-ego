import type { LookSectionProps } from "../types-look";

/** One part of the look under its name. */
export function LookSection({
  title,
  children,
}: Readonly<LookSectionProps>): React.ReactElement {
  return (
    <section
      aria-label={title}
      className="flex flex-col gap-3 border-t border-[var(--color-neon-card-border)] pt-4 first:border-t-0 first:pt-0"
    >
      <h3 className="text-sm font-semibold">{title}</h3>
      {children}
    </section>
  );
}
