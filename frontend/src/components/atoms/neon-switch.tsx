import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { NEON_CYAN, TEXT_DIM } from "@/constants/neon";

export interface NeonSwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  "aria-label": string;
  "aria-describedby"?: string;
  disabled?: boolean;
  /** The change is being saved: a small sign on the switch, and no second press. */
  busy?: boolean;
}

/** An on/off switch; a touch screen gets a taller area around the same drawing. */
export function NeonSwitch({
  checked,
  onChange,
  disabled = false,
  busy = false,
  ...labels
}: Readonly<NeonSwitchProps>): React.ReactElement {
  return (
    <button
      {...labels}
      type="button"
      role="switch"
      aria-checked={checked}
      aria-busy={busy}
      disabled={disabled || busy}
      onClick={() => onChange(!checked)}
      className="flex min-h-8 w-[52px] shrink-0 items-center rounded-full focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-neon-cyan)] disabled:cursor-not-allowed disabled:opacity-60 [@media(pointer:coarse)]:min-h-11"
    >
      <span
        aria-hidden="true"
        className="flex h-[30px] w-[52px] items-center rounded-full p-1 transition-colors motion-reduce:transition-none forced-colors:border"
        style={{ background: checked ? NEON_CYAN : TEXT_DIM }}
      >
        <span
          className={`flex h-[22px] w-[22px] items-center justify-center rounded-full bg-[rgb(var(--rgb-ground))] transition-transform motion-reduce:transition-none forced-colors:bg-[ButtonText] ${checked ? "translate-x-[22px]" : ""}`}
        >
          {busy && <NeonSpinner size="sm" aria-hidden="true" />}
        </span>
      </span>
    </button>
  );
}
