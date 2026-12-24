"use client";

import {
  useRef,
  type FocusEvent,
  type KeyboardEvent,
  type MouseEvent,
} from "react";

const ESCAPE_KEY = "Escape";
const LINK_SELECTOR = "a";
const BAR_CLASS =
  "h-0.5 w-5 rounded bg-neon-cyan transition-transform motion-reduce:transition-none";

interface PublicMenuProps {
  openLabel: string;
  closeLabel: string;
  children: React.ReactNode;
}

/**
 * The menu button of small screens and the panel it opens. A native disclosure,
 * so it opens without JavaScript; the script only closes it after a choice, on
 * Escape, and when the focus leaves it for the page behind.
 */
export function PublicMenu({
  openLabel,
  closeLabel,
  children,
}: Readonly<PublicMenuProps>): React.ReactElement {
  const button = useRef<HTMLElement>(null);

  const closeOnChoice = (event: MouseEvent<HTMLDetailsElement>): void => {
    if ((event.target as Element).closest(LINK_SELECTOR)) {
      event.currentTarget.open = false;
    }
  };
  const closeOnEscape = (event: KeyboardEvent<HTMLDetailsElement>): void => {
    if (event.key !== ESCAPE_KEY || !event.currentTarget.open) return;
    event.currentTarget.open = false;
    button.current?.focus();
  };
  const closeOnLeave = (event: FocusEvent<HTMLDetailsElement>): void => {
    const next = event.relatedTarget;
    if (next && !event.currentTarget.contains(next)) {
      event.currentTarget.open = false;
    }
  };

  return (
    <details
      className="group lg:hidden"
      data-testid="public-menu"
      onClick={closeOnChoice}
      onKeyDown={closeOnEscape}
      onBlur={closeOnLeave}
    >
      <summary
        ref={button}
        className="flex size-11 cursor-pointer list-none flex-col items-center justify-center gap-1.5 rounded-md border border-[rgba(0,212,255,0.15)] [&::-webkit-details-marker]:hidden"
      >
        <span
          aria-hidden="true"
          className={`${BAR_CLASS} group-open:translate-y-1 group-open:rotate-45`}
        />
        <span
          aria-hidden="true"
          className={`${BAR_CLASS} group-open:-translate-y-1 group-open:-rotate-45`}
        />
        <span className="sr-only group-open:hidden">{openLabel}</span>
        <span className="sr-only hidden group-open:inline">{closeLabel}</span>
      </summary>
      <div className="absolute inset-x-0 top-full max-h-[calc(100dvh-5rem)] overflow-y-auto border-b border-[rgba(0,212,255,0.15)] bg-bg-deep px-4 pb-5 pt-2 shadow-[0_24px_40px_rgba(0,0,0,0.5)] sm:px-6">
        {children}
      </div>
    </details>
  );
}
