import { useTranslations } from "next-intl";
import type { CompanyMode } from "./company-form";

/** The profile's formats as radio buttons, each with what it is for. */
export function CompanyModeField({
  modes,
  value,
  onChange,
}: Readonly<{
  modes: readonly CompanyMode[];
  value: CompanyMode | undefined;
  onChange: (mode: CompanyMode) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate");
  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("formatLabel")}</legend>
      {modes.length === 0 && (
        <p role="alert" className="mt-2 text-sm text-neon-red">
          {t("noFormat")}
        </p>
      )}
      <div className="mt-2 flex flex-col gap-1">
        {modes.map((mode) => (
          <label
            key={mode}
            className="-mx-3 grid cursor-pointer grid-cols-[20px_1fr] gap-x-3 rounded-md p-3 hover:bg-bg-elevated has-checked:bg-bg-elevated"
          >
            <input
              type="radio"
              name="content_mode"
              value={mode}
              checked={mode === value}
              onChange={() => onChange(mode)}
              className="mt-1 h-4 w-4 accent-neon-cyan"
            />
            <span>
              <span className="block font-semibold">
                {t(`modes.${mode}.name`)}
              </span>
              <span className="block text-sm text-text-muted">
                {t(`modes.${mode}.description`)}
              </span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
