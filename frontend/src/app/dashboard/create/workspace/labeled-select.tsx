import { TEXT_MUTED } from "@/constants/neon";
import { SelectSkeleton } from "./select-skeleton";
import { INPUT_FOCUS_CLASS, inputStyle } from "./section-styles";

export interface LabeledSelectOption {
  value: string;
  label: string;
}

export interface LabeledSelectProps {
  label: string;
  value: string;
  options: readonly LabeledSelectOption[];
  onChange: (value: string) => void;
  /** The choices are still on their way. */
  pending?: boolean;
  /** Bottom margin on the field wrapper (omit for the last field). */
  marginBottom?: string;
}

/** Labelled `<select>` for the create-carousel sections. */
export function LabeledSelect({
  label,
  value,
  options,
  onChange,
  pending = false,
  marginBottom,
}: Readonly<LabeledSelectProps>): React.ReactElement {
  if (pending) {
    return (
      <div style={marginBottom ? { marginBottom } : undefined}>
        <p className="mb-1.5 text-xs text-text-muted">{label}</p>
        <SelectSkeleton />
      </div>
    );
  }
  return (
    <div style={marginBottom ? { marginBottom } : undefined}>
      <label
        style={{
          fontSize: "12px",
          color: TEXT_MUTED,
          marginBottom: "6px",
          display: "block",
        }}
      >
        {label}
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className={INPUT_FOCUS_CLASS}
          style={{ ...inputStyle, marginTop: "6px" }}
        >
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
