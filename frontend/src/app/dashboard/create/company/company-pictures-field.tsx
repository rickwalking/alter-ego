import { useTranslations } from "next-intl";
import type { SlideDesign } from "@/constants/slide-designs";
import { CompanyChoice } from "./company-choice";
import {
  COMPANY_PICTURE_STYLES,
  NO_PICTURES,
  takesPictures,
  type CompanyPictures,
} from "./company-pictures";

const GROUP = "pictures";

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
          <CompanyChoice
            group={GROUP}
            value={NO_PICTURES}
            name={t("noneName")}
            description={t("noneDescription")}
            checked={value === NO_PICTURES}
            onChoose={() => onChange(NO_PICTURES)}
          />
          {COMPANY_PICTURE_STYLES.map((style) => (
            <CompanyChoice
              key={style}
              group={GROUP}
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
