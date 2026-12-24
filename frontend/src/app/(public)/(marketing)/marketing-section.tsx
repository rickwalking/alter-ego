import { ScrollReveal } from "@/components/scroll-reveal";
import type { MarketingSectionProps } from "@/app/(public)/(marketing)/types";

/** One homepage section: its heading, an optional intro and its content. */
export function MarketingSection({
  id,
  title,
  intro,
  testId,
  children,
}: Readonly<MarketingSectionProps>): React.ReactElement {
  return (
    <ScrollReveal>
      <section
        id={id}
        className="relative z-[1] scroll-mt-20 py-10 sm:py-14"
        data-testid={testId}
      >
        <div className="mx-auto max-w-[1200px] px-6">
          <h2 className="text-[clamp(28px,4vw,40px)] font-extrabold leading-tight tracking-tight text-text-primary">
            {title}
          </h2>
          {intro ? (
            <p className="mt-3 max-w-[60ch] text-text-muted">{intro}</p>
          ) : null}
          <div className="mt-8">{children}</div>
        </div>
      </section>
    </ScrollReveal>
  );
}
