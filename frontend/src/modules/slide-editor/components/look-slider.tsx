import { useId } from "react";
import type { LookSliderProps } from "../types-look";

/** One amount of the look, with its value beside it. */
export function LookSlider({
  label,
  value,
  range: { min, max, unit },
  onChange,
}: Readonly<LookSliderProps>): React.ReactElement {
  const id = useId();
  const shown = `${value}${unit}`;
  return (
    <div className="grid grid-cols-[1fr_auto] items-center gap-x-3">
      <label htmlFor={id} className="text-sm">
        {label}
      </label>
      <output
        htmlFor={id}
        aria-hidden="true"
        className="text-right text-sm tabular-nums text-text-muted"
      >
        {shown}
      </output>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        value={value}
        aria-valuetext={shown}
        onChange={(event) => onChange(Number(event.target.value))}
        className="col-span-2 h-11 w-full cursor-pointer rounded-md accent-[var(--color-neon-cyan)] focus-visible:outline-2 focus-visible:outline-neon-cyan disabled:cursor-not-allowed disabled:opacity-50 lg:h-7"
      />
    </div>
  );
}
