import { useTranslations } from "next-intl";
import { NeonSelect } from "@/components/atoms/neon-select";
import { NeonLabelledField } from "@/components/molecules/neon-labelled-field";
import { EVALUATION_METHODS, SCORING_SCALES } from "@/schemas/rubric";
import type { CriterionDraft } from "./rubric-form-model";
import type { CriterionEdit } from "./use-rubric-form";

interface FieldProps {
  criterion: CriterionDraft;
  id: (field: string) => string;
  set: (field: CriterionEdit["field"]) => (value: string) => void;
}

/** How a criterion is scored; a company's is always scored by the studio, from 0 to 100. */
export function CriterionMethodFields({
  criterion,
  id,
  set,
}: Readonly<FieldProps>): React.ReactElement {
  const t = useTranslations("rubrics");
  return (
    <>
      <NeonLabelledField
        id={id("evaluation_method")}
        label={t("form.evaluationMethod")}
      >
        <NeonSelect
          id={id("evaluation_method")}
          value={criterion.evaluation_method}
          onChange={(e) => set("evaluation_method")(e.target.value)}
        >
          {EVALUATION_METHODS.map((method) => (
            <option key={method} value={method}>
              {t(`evaluationMethod.${method}`)}
            </option>
          ))}
        </NeonSelect>
      </NeonLabelledField>
      <NeonLabelledField
        id={id("scoring_scale")}
        label={t("form.scoringScale")}
      >
        <NeonSelect
          id={id("scoring_scale")}
          value={criterion.scoring_scale}
          onChange={(e) => set("scoring_scale")(e.target.value)}
        >
          {SCORING_SCALES.map((scale) => (
            <option key={scale} value={scale}>
              {t(`scoringScale.${scale}`)}
            </option>
          ))}
        </NeonSelect>
      </NeonLabelledField>
    </>
  );
}
