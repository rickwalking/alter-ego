import type { NoticeProps } from "../types";

export const NOTICE_BUTTON = "h-11 lg:h-9";

/** One thing a person has to know, above the slides. */
export function Notice({
  children,
  urgent,
}: Readonly<NoticeProps>): React.ReactElement {
  return (
    <div
      role={urgent ? "alert" : "status"}
      className="flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-[var(--color-neon-card-border)] bg-bg-elevated px-3 py-2 text-sm lg:px-5"
    >
      {children}
    </div>
  );
}
