"use client";

import { useCallback, useMemo, useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import {
  CreateTemplateSection,
  CreateThemeSection,
  CreateTopicSection,
} from "@/app/dashboard/create/create-form-sections";
import { CreateSidebar } from "@/app/dashboard/create/create-sidebar";
import { CreateDesignSection } from "@/app/dashboard/create/workspace/create-design-section";
import { CreateModeSection } from "@/app/dashboard/create/workspace/create-mode-section";
import { CreatePovSection } from "@/app/dashboard/create/workspace/create-pov-section";
import { useDefaultPersona } from "@/app/dashboard/create/use-default-persona";
import {
  carouselRubrics,
  useDefaultRubric,
} from "@/app/dashboard/create/use-default-rubric";
import { CreatePhotoSection } from "@/app/dashboard/create/workspace/create-photo-section";
import { usePovPhoto } from "@/app/dashboard/create/use-pov-photo";
import { CreateProgressSteps } from "@/app/dashboard/create/create-progress-steps";
import { CREATE_STEP_IDS } from "@/app/dashboard/create/step-ids";
import { CoverRefusedNotice } from "@/app/dashboard/create/cover-refused-notice";
import { useCreateWithCover } from "@/app/dashboard/create/use-create-with-cover";
import { CreateFormStatus } from "@/app/dashboard/create/workspace/select-skeleton";
import { CreateCoverSection } from "@/app/dashboard/create/workspace/create-cover-section";
import {
  INITIAL_CREATE_FORM_STATE,
  isPovForm,
  showsTemplatePicker,
  showsPhotoSection,
  wantsNewCover,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import { CoverPromptField } from "@/modules/editorial";
import { usePaletteCatalog } from "@/modules/palette";
import { usePersonas } from "@/modules/persona";
import { useRubrics } from "@/modules/quality";
import {
  buildThemeOptions,
  findThemePalette,
} from "@/app/dashboard/create/theme-options";
import { DEFAULT_IMAGE_PRESET } from "@/constants/create";

const COVER_PROMPT_FIELD_ID = "create-cover-prompt";

/**
 * The personal studio's wizard. Any form change clears the error: an error
 * about the previous input is stale.
 */
export function PersonalCreate(): React.ReactElement {
  const locale = useLocale();
  const t = useTranslations("create");
  const creation = useCreateWithCover();
  const { clearError } = creation;
  const { data: catalog, isLoading: themesLoading } = usePaletteCatalog();
  const themeOptions = useMemo(
    () => buildThemeOptions(catalog, locale, t("themes.auto")),
    [catalog, locale, t],
  );
  const [form, setForm] = useState<CreateCarouselFormState>({
    ...INITIAL_CREATE_FORM_STATE,
    imagePreset: DEFAULT_IMAGE_PRESET,
  });
  const coverPalette = useMemo(
    () => findThemePalette(catalog, form.theme, locale),
    [catalog, form.theme, locale],
  );

  const handleChange = useCallback(
    (patch: Partial<CreateCarouselFormState>): void => {
      setForm((prev) => ({ ...prev, ...patch }));
      clearError();
    },
    [clearError],
  );
  const personasLoad = usePersonas();
  const { personas } = personasLoad;
  const selectPersona = useCallback(
    (personaId: string) => handleChange({ personaId }),
    [handleChange],
  );
  useDefaultPersona(personas, selectPersona);
  const rubricsLoad = useRubrics();
  const { rubrics: allRubrics } = rubricsLoad;
  const rubrics = useMemo(() => carouselRubrics(allRubrics), [allRubrics]);
  const selectRubric = useCallback(
    (rubricId: string) => handleChange({ rubricId }),
    [handleChange],
  );
  useDefaultRubric(rubrics, selectRubric);
  const selectPhoto = useCallback(
    (hookAssetId: string) => handleChange({ hookAssetId }),
    [handleChange],
  );
  const povPhoto = usePovPhoto(form.hookAssetId, selectPhoto);

  const newCover = wantsNewCover(form);
  const promptField = (
    <CoverPromptField
      id={COVER_PROMPT_FIELD_ID}
      topic={form.topic}
      palette={coverPalette}
      value={form.coverPrompt}
      hint={newCover ? t("cover.promptHint") : undefined}
      onChange={(coverPrompt) => handleChange({ coverPrompt })}
    />
  );

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: "Inter, system-ui, sans-serif" }}
    >
      <NeonTopBar
        title={t("topBar.title")}
        breadcrumb={[{ label: t("topBar.newProject") }]}
      />

      <div className="p-7">
        <CreateFormStatus
          lists={[personasLoad.loading, rubricsLoad.loading, themesLoading]}
        />
        <CreateProgressSteps
          activeStepId={CREATE_STEP_IDS.BRIEF}
          onStepChange={() => undefined}
        />
        <div className="grid grid-cols-1 gap-6 md:grid-cols-[minmax(0,1fr)_360px]">
          <div
            role="tabpanel"
            id={`create-step-${CREATE_STEP_IDS.BRIEF}`}
            aria-labelledby={`create-tab-${CREATE_STEP_IDS.BRIEF}`}
            className="flex flex-col gap-6"
          >
            <CreateModeSection
              form={form}
              onChange={handleChange}
              personas={personas}
              rubrics={rubrics}
              personasLoad={personasLoad}
              rubricsLoad={rubricsLoad}
            />
            <CreateTopicSection form={form} onChange={handleChange} />
            {isPovForm(form) && (
              <CreatePovSection form={form} onChange={handleChange} />
            )}
            {isPovForm(form) && (
              <CreateCoverSection
                form={form}
                onChange={handleChange}
                promptField={promptField}
              />
            )}
            {isPovForm(form) && showsPhotoSection(form) && (
              <CreatePhotoSection
                {...povPhoto.section}
                promptField={newCover ? undefined : promptField}
              />
            )}
            <CreateDesignSection form={form} onChange={handleChange} />
            {showsTemplatePicker(form) && (
              <CreateTemplateSection form={form} onChange={handleChange} />
            )}
            <CreateThemeSection
              form={form}
              onChange={handleChange}
              themeOptions={themeOptions}
              themesLoading={themesLoading}
            />
          </div>
          <CreateSidebar
            form={form}
            onSubmit={() => void creation.submit(form)}
            isPending={creation.pending}
            error={creation.error}
            notice={
              creation.refused && (
                <CoverRefusedNotice
                  refused={creation.refused}
                  onOpen={creation.open}
                />
              )
            }
          />
        </div>
      </div>
    </div>
  );
}
