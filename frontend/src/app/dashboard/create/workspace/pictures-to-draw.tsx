"use client";

import { useTranslations } from "next-intl";

const CHOICE_CLASS =
  "flex min-h-11 cursor-pointer items-center gap-2 rounded-md px-3 transition-colors hover:bg-accent-brand/10";
const BOX_CLASS = "size-4 accent-accent-brand";

export interface PicturesToDrawProps {
  /** The slides that have a picture. */
  numbers: readonly number[];
  picked: readonly number[];
  onPick: (picked: number[]) => void;
}

interface ChoiceProps {
  label: string;
  checked: boolean;
  onToggle: () => void;
}

function Choice({
  label,
  checked,
  onToggle,
}: Readonly<ChoiceProps>): React.JSX.Element {
  return (
    <label className={CHOICE_CLASS}>
      <input
        type="checkbox"
        className={BOX_CLASS}
        checked={checked}
        onChange={onToggle}
      />
      {label}
    </label>
  );
}

/** Which pictures are drawn again; the ones without a tick stay as they are. */
export function PicturesToDraw({
  numbers,
  picked,
  onPick,
}: Readonly<PicturesToDrawProps>): React.JSX.Element {
  const t = useTranslations("create.slidesStep.again.pictures");
  const all = numbers.every((number) => picked.includes(number));
  const toggle = (number: number): void => {
    onPick(
      picked.includes(number)
        ? picked.filter((each) => each !== number)
        : [...picked, number].sort((a, b) => a - b),
    );
  };
  return (
    <fieldset>
      <legend className="font-semibold">{t("which")}</legend>
      <div className="-mx-3 flex flex-wrap tabular-nums">
        {numbers.map((number) => (
          <Choice
            key={number}
            label={t("slide", { number })}
            checked={picked.includes(number)}
            onToggle={() => toggle(number)}
          />
        ))}
        {numbers.length > 1 ? (
          <Choice
            label={t("all")}
            checked={all}
            onToggle={() => onPick(all ? [] : [...numbers])}
          />
        ) : null}
      </div>
      <p role="status" className="text-text-muted">
        {picked.length > 0
          ? t("plan", { count: picked.length, list: picked.join(", ") })
          : null}
      </p>
    </fieldset>
  );
}
