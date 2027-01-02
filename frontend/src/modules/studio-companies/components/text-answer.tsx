import { NeonInput } from "@/components/atoms/neon-input";
import { NeonFormField } from "@/components/molecules/neon-form-field";
import type { TextAnswerProps } from "../types";

/** One answer written in a line. */
export function TextAnswer({
  id,
  label,
  value,
  length,
  hint,
  required = true,
  pattern,
  onChange,
}: Readonly<TextAnswerProps>): React.ReactElement {
  return (
    <NeonFormField required={false} label={label} name={id} hint={hint}>
      <NeonInput
        id={id}
        required={required}
        pattern={pattern}
        minLength={length.min}
        maxLength={length.max}
        value={value}
        onChange={({ target }) => onChange(target.value)}
      />
    </NeonFormField>
  );
}
