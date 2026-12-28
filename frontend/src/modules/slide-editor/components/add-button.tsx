import { Plus } from "lucide-react";
import type { AddButtonProps } from "../types-points";

/** One more item at the end of a list. */
export function AddButton({
  disabled,
  onAdd,
  children,
}: Readonly<AddButtonProps>): React.ReactElement {
  return (
    <button
      type="button"
      disabled={disabled}
      className="flex min-h-11 w-full items-center justify-center gap-2 rounded-md border border-dashed border-[var(--color-neon-card-border)] text-sm hover:bg-neon-cyan-dim disabled:cursor-not-allowed disabled:opacity-50"
      onClick={onAdd}
    >
      <Plus className="size-4" aria-hidden="true" />
      {children}
    </button>
  );
}
