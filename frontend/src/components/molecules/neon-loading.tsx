import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";

const UPDATING_KEY = "updating";
/** How much of its line a line of text fills. */
const TEXT_FILL = "60%";

export interface LoadingRegionProps {
  /** What is loading: a key of the `studioLoading` texts. */
  what: string;
  /** The shapes of the content that is on its way. */
  children: ReactNode;
  className?: string;
}

/**
 * A first load: the shapes of the content, which screen readers skip, and one
 * sentence that says what is loading, which only they read. The sentence stays
 * outside the busy part, or some screen readers would hold it back.
 */
export function LoadingRegion({
  what,
  children,
  className,
}: Readonly<LoadingRegionProps>): React.ReactElement {
  const t = useTranslations("studioLoading");
  return (
    <div className={cn("relative", className)} data-testid={`loading-${what}`}>
      <p role="status" className="sr-only">
        {t(what)}
      </p>
      <div aria-hidden="true" aria-busy="true" className="contents">
        {children}
      </div>
    </div>
  );
}

export interface RefreshAreaProps {
  refreshing: boolean;
  children: ReactNode;
  className?: string;
}

/**
 * Content that loads again: it stays on the screen, and a small sign floats
 * over its corner, so nothing moves.
 */
export function RefreshArea({
  refreshing,
  children,
  className,
}: Readonly<RefreshAreaProps>): React.ReactElement {
  const t = useTranslations("studioLoading");
  return (
    <div className={cn("relative", className)}>
      {refreshing && (
        <p
          role="status"
          className="pointer-events-none absolute -top-3 right-0 z-10 flex items-center gap-2 rounded-full border border-[color:var(--color-neon-cyan-border-30)] bg-bg-card px-3 py-1 text-xs text-text-primary"
        >
          <NeonSpinner size="sm" aria-hidden="true" />
          {t(UPDATING_KEY)}
        </p>
      )}
      <div aria-busy={refreshing} className="contents">
        {children}
      </div>
    </div>
  );
}

export interface SkeletonRepeatProps {
  count: number;
  children: ReactNode;
}

/** The same shape, several times. */
export function SkeletonRepeat({
  count,
  children,
}: Readonly<SkeletonRepeatProps>): React.ReactElement {
  return (
    <>
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="contents">
          {children}
        </div>
      ))}
    </>
  );
}

export interface SkeletonLineProps {
  /** The height of the real line, in pixels. */
  height: number;
  width: string | number;
  className?: string;
}

/** One line of text, in a box as tall as the real line. */
export function SkeletonLine({
  height,
  width,
  className,
}: Readonly<SkeletonLineProps>): React.ReactElement {
  return (
    <div className={cn("flex items-center", className)} style={{ height }}>
      <NeonSkeleton className="max-w-full" height={TEXT_FILL} width={width} />
    </div>
  );
}
