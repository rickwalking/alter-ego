const CHOICE_CLASS =
  "grid cursor-pointer grid-cols-[20px_1fr] gap-x-3 rounded-md p-3 hover:bg-bg-elevated has-checked:bg-bg-elevated has-focus-visible:outline-2 has-focus-visible:outline-neon-cyan";

interface CompanyChoiceProps {
  /** Which choice of the form it belongs to. */
  group: string;
  value: string;
  name: string;
  description: string;
  checked: boolean;
  onChoose: () => void;
}

/** One of several things to choose from, said in plain words. */
export function CompanyChoice({
  group,
  value,
  name,
  description,
  checked,
  onChoose,
}: Readonly<CompanyChoiceProps>): React.ReactElement {
  return (
    <label className={CHOICE_CLASS}>
      <input
        type="radio"
        name={group}
        value={value}
        checked={checked}
        onChange={onChoose}
        className="mt-1 h-4 w-4 accent-neon-cyan"
      />
      <span>
        <span className="block font-semibold">{name}</span>
        <span className="block text-sm text-text-muted">{description}</span>
      </span>
    </label>
  );
}
