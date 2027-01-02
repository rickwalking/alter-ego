import Image from "next/image";
import { useTranslations } from "next-intl";
import {
  SLIDE_DESIGNS,
  SLIDE_DESIGN_PREVIEW,
  STUDIO_DESIGN,
  type SlideDesign,
  type SlideDesignOption,
} from "@/constants/slide-designs";
import { cn } from "@/lib/utils";

const FAMILIES = SLIDE_DESIGNS.filter(({ value }) => value !== STUDIO_DESIGN);

const LARGE_PREVIEW_CLASS = "col-span-2 col-start-2 mt-2 w-full max-w-[360px]";
/** On a phone only the chosen design is shown large, so that all of them fit. */
const SMALL_PREVIEW_CLASS =
  "w-24 sm:col-span-2 sm:col-start-2 sm:mt-2 sm:w-full sm:max-w-[360px]";

const CHOICE_CLASS =
  "relative grid cursor-pointer grid-cols-[20px_1fr_auto] gap-x-3 rounded-md px-3 py-2 sm:py-3 hover:bg-bg-elevated has-checked:bg-bg-elevated has-focus-visible:outline-2 has-focus-visible:outline-neon-cyan";

interface DesignChoiceProps {
  option?: SlideDesignOption;
  name: string;
  description: string;
  checked: boolean;
  onChoose: () => void;
}

function DesignChoice({
  option,
  name,
  description,
  checked,
  onChoose,
}: Readonly<DesignChoiceProps>): React.ReactElement {
  return (
    <label className={CHOICE_CLASS}>
      <input
        type="radio"
        name="visual_template"
        value={option?.value ?? STUDIO_DESIGN}
        checked={checked}
        onChange={onChoose}
        className="mt-1 h-4 w-4 accent-neon-cyan"
      />
      <span>
        <span className="block font-semibold">{name}</span>
        <span
          className={cn(
            "block text-sm text-text-muted",
            !checked && "max-sm:sr-only",
          )}
        >
          {description}
        </span>
      </span>
      {option ? (
        <Image
          src={option.preview}
          alt=""
          width={SLIDE_DESIGN_PREVIEW.WIDTH}
          height={SLIDE_DESIGN_PREVIEW.HEIGHT}
          className={cn(
            "h-auto rounded",
            checked ? LARGE_PREVIEW_CLASS : SMALL_PREVIEW_CLASS,
          )}
          unoptimized
        />
      ) : null}
    </label>
  );
}

/** The company's usual design, or a family drawn in the company's colours. */
export function CompanyDesignField({
  value,
  onChange,
}: Readonly<{
  value: SlideDesign;
  onChange: (design: SlideDesign) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate.design");
  const names = useTranslations("create.design.options");
  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("label")}</legend>
      <p className="mt-1 text-sm text-text-muted">{t("hint")}</p>
      <div className="-mx-3 mt-2 flex flex-col gap-1">
        <DesignChoice
          name={t("usualName")}
          description={t("usualDescription")}
          checked={value === STUDIO_DESIGN}
          onChoose={() => onChange(STUDIO_DESIGN)}
        />
        {FAMILIES.map((option) => (
          <DesignChoice
            key={option.labelKey}
            option={option}
            name={names(`${option.labelKey}.name`)}
            description={names(`${option.labelKey}.desc`)}
            checked={value === option.value}
            onChoose={() => onChange(option.value)}
          />
        ))}
      </div>
    </fieldset>
  );
}
