const MAX_LENGTH = 500;

/** A required two-line text field with its label and hint. */
export function CompanyTextField({
  name,
  label,
  hint,
  value,
  onChange,
}: Readonly<{
  name: string;
  label: string;
  hint: string;
  value: string;
  onChange: (value: string) => void;
}>): React.ReactElement {
  const id = `company-${name}`;
  return (
    <div>
      <label htmlFor={id} className="text-sm font-semibold">
        {label}
      </label>
      <textarea
        id={id}
        name={name}
        rows={2}
        required
        maxLength={MAX_LENGTH}
        aria-describedby={`${id}-hint`}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="mt-2 block w-full resize-y rounded-md border border-[var(--color-neon-input-border)] bg-[var(--color-neon-input-bg)] p-3 text-base"
      />
      <p id={`${id}-hint`} className="mt-2 text-sm text-text-muted">
        {hint}
      </p>
    </div>
  );
}
