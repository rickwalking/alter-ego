"use client";

import {
  useEffect,
  useRef,
  useState,
  type CSSProperties,
  type ReactNode,
} from "react";
import { useMediaQuery } from "@/lib/use-media-query";

const REDUCED_MOTION_QUERY = "(prefers-reduced-motion: reduce)";
const REVEAL_EASING = "0.7s cubic-bezier(0.22, 1, 0.36, 1)";

/** `static` is the server HTML: readable, with no motion styles at all. */
type RevealPhase = "static" | "hidden" | "revealed";

interface ScrollRevealProps {
  children: ReactNode;
  className?: string;
  delay?: number;
}

function revealStyle(
  phase: RevealPhase,
  delay: number,
): CSSProperties | undefined {
  if (phase === "static") return undefined;
  if (phase === "hidden") {
    return { opacity: 0, transform: "translateY(24px)" };
  }
  return {
    opacity: 1,
    transform: "translateY(0)",
    transition: `opacity ${REVEAL_EASING} ${delay}ms, transform ${REVEAL_EASING} ${delay}ms`,
  };
}

/**
 * Fades its children in when they are scrolled into view. The motion is an
 * enhancement: content is visible in the server HTML, and only a section still
 * below the fold is hidden, once JavaScript runs and motion is allowed. A
 * section already on screen is left alone so it never blinks.
 */
export function ScrollReveal({
  children,
  className,
  delay = 0,
}: Readonly<ScrollRevealProps>): React.ReactElement {
  const ref = useRef<HTMLDivElement>(null);
  const [phase, setPhase] = useState<RevealPhase>("static");
  const reducedMotion = useMediaQuery(REDUCED_MOTION_QUERY);

  useEffect(() => {
    const el = ref.current;
    if (!el || reducedMotion) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const latest = entries.at(-1);
        if (!latest) return;
        const belowFold =
          !latest.isIntersecting &&
          latest.boundingClientRect.top >= window.innerHeight;
        if (belowFold) {
          setPhase("hidden");
          return;
        }
        setPhase((current) => (current === "hidden" ? "revealed" : current));
        observer.disconnect();
      },
      { threshold: 0.1, rootMargin: "0px 0px -40px 0px" },
    );

    observer.observe(el);
    return () => {
      observer.disconnect();
    };
  }, [reducedMotion]);

  return (
    <div
      ref={ref}
      className={className}
      style={reducedMotion ? undefined : revealStyle(phase, delay)}
    >
      {children}
    </div>
  );
}
