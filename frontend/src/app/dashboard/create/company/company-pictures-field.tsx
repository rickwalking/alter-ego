import { useTranslations } from "next-intl";
import type { SlideDesign } from "@/constants/slide-designs";
import {
  COMPANY_PICTURE_STYLES,
  NO_PICTURES,
  takesPictures,
  type CompanyPictures,
} from "./company-pictures";

const CHOICE_CLASS =
  "grid cursor-pointer grid-cols-[20px_1fr] gap-x-3 rounded-md p-3 hover:bg-bg-elevated has-checked:bg-bg-elevated has-focus-visible:outline-2 has-focus-visible:outline-neon-cyan";

interface PicturesChoiceProps {
  value: CompanyPictures;
  name: string;
  description: string;
  checked: boolean;
  onChoose: () => void;
}

function PicturesChoice({
  value,
  name,
  description,
  checked,
  onChoose,
}: Readonly<PicturesChoiceProps>): React.ReactElement {
  return (
    <label className={CHOICE_CLASS}>
      <input
        type="radio"
        name="pictures"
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

/** The design's own drawings, or generated pictures in one of the styles. */
export function CompanyPicturesField({
  design,
  value,
  onChange,
}: Readonly<{
  design: SlideDesign;
  value: CompanyPictures;
  onChange: (pictures: CompanyPictures) => void;
}>): React.ReactElement {
  const t = useTranslations("companyCreate.pictures");
  const canChoose = takesPictures(design);
  return (
    <fieldset>
      <legend className="text-sm font-semibold">{t("label")}</legend>
      <p className="mt-1 text-sm text-text-muted">
        {t(canChoose ? "hint" : "drawnWhole")}
      </p>
      {canChoose ? (
        <div className="-mx-3 mt-2 flex flex-col gap-1">
          <PicturesChoice
            value={NO_PICTURES}
            name={t("noneName")}
            description={t("noneDescription")}
            checked={value === NO_PICTURES}
            onChoose={() => onChange(NO_PICTURES)}
          />
          {COMPANY_PICTURE_STYLES.map((style) => (
            <PicturesChoice
              key={style}
              value={style}
              name={t(`styles.${style}.name`)}
              description={t(`styles.${style}.description`)}
              checked={value === style}
              onChoose={() => onChange(style)}
            />
          ))}
        </div>
      ) : null}
    </fieldset>
  );
}
