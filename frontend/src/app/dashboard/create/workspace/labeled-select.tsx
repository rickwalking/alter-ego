import { TEXT_MUTED } from "@/constants/neon";
import { LoadProblem } from "@/components/molecules/load-problem";
import { SelectSkeleton } from "./select-skeleton";
import { INPUT_FOCUS_CLASS, inputStyle } from "./section-styles";

export interface LabeledSelectOption {
  value: string;
  label: string;
}

/** How the choices of a select are read. */
export interface ChoicesLoad {
  loading: boolean;
  error: string | null;
  refetch: () => unknown;
}

export interface LabeledSelectProps {
  label: string;
  value: string;
  options: readonly LabeledSelectOption[];
  onChange: (value: string) => void;
  /** Its choices come from the server; `what` names them when they fail. */
  source?: { what: string; load: ChoicesLoad };
  /** Bottom margin on the field wrapper (omit for the last field). */
  marginBottom?: string;
}

/** Labelled `<select>` for the create-carousel sections. */
export function LabeledSelect({
  label,
  value,
  options,
  onChange,
  source,
  marginBottom,
}: Readonly<LabeledSelectProps>): React.ReactElement {
  if (source?.load.loading) {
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
      {source?.load.error && (
        <LoadProblem
          what={source.what}
          onRetry={source.load.refetch}
          className="mb-4 mt-2"
        />
      )}
    </div>
  );
}
