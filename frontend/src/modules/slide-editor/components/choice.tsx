import { cn } from "@/lib/utils";
import type { ChoiceProps } from "../types-look";

/** A few values side by side, one of them chosen; none while the value is another. */
export function Choice<Value extends string>({
  label,
  hideLabel = false,
  value,
  options,
  onChoose,
}: Readonly<ChoiceProps<Value>>): React.ReactElement {
  return (
    <div role="group" aria-label={label}>
      {hideLabel ? null : (
        <span aria-hidden="true" className="mb-1.5 block text-sm">
          {label}
        </span>
      )}
      <div className="flex flex-wrap gap-1.5">
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={option.value === value}
            className={cn(
              "min-h-11 rounded-md border px-3 text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-50 lg:min-h-9",
              option.value === value
                ? "border-neon-cyan bg-neon-cyan-dim font-semibold"
                : "border-[var(--color-neon-card-border)] hover:bg-neon-cyan-dim",
            )}
            onClick={() => onChoose(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );
}
