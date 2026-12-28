"use client";

import Link from "next/link";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { cn } from "@/lib/utils";
import type {
  ChannelBlockProps,
  ChannelLinkProps,
  ChannelStatusProps,
  TextButtonProps,
} from "./types";

const TEXT_ACTION =
  "text-sm text-neon-cyan underline underline-offset-4 disabled:cursor-not-allowed disabled:opacity-50 [@media(pointer:coarse)]:min-h-11";

const TONES = {
  good: "font-semibold text-neon-green",
  bad: "font-semibold text-neon-red",
  plain: "text-text-muted",
} as const;

/** One place the carousel goes to, with what can be done there. */
export function ChannelBlock({
  title,
  hint,
  children,
}: Readonly<ChannelBlockProps>): React.ReactElement {
  return (
    <section
      aria-label={title}
      className="space-y-2.5 border-t border-[var(--color-border)] pt-4"
    >
      <div>
        <h3 className="text-base font-semibold">{title}</h3>
        {hint ? <p className="text-sm text-text-muted">{hint}</p> : null}
      </div>
      {children}
    </section>
  );
}

/** How the channel stands, in green, red or plain. */
export function ChannelStatus({
  tone,
  children,
}: Readonly<ChannelStatusProps>): React.ReactElement {
  return (
    <p
      role={tone === "bad" ? "alert" : "status"}
      className={cn("text-sm", TONES[tone])}
    >
      {children}
    </p>
  );
}

/** A link of a channel, in a new tab when it leaves the page. */
export function ChannelLink({
  href,
  external = true,
  children,
}: Readonly<ChannelLinkProps>): React.ReactElement {
  return (
    <Link
      href={href}
      className={cn(TEXT_ACTION, "inline-flex items-center")}
      {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
    >
      {children}
    </Link>
  );
}

/** A small action that reads like a link. */
export function TextButton({
  onClick,
  disabled,
  pending = false,
  children,
}: Readonly<TextButtonProps>): React.ReactElement {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled === true || pending}
      aria-busy={pending}
      className={cn(TEXT_ACTION, "inline-flex items-center gap-2")}
    >
      {pending ? (
        <NeonSpinner size="sm" role="presentation" aria-hidden="true" />
      ) : null}
      {children}
    </button>
  );
}
