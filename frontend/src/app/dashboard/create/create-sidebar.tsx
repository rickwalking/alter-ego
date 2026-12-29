"use client";

import { useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import {
  BG_CARD,
  BG_DEEP,
  CYAN_GRADIENT,
  NEON_AMBER,
  NEON_AMBER_DIM,
  TEXT,
  TEXT_DIM,
} from "@/constants/neon";
import { CREATE_TEMPLATES } from "@/app/dashboard/create/constants";
import { canSubmitCreateForm } from "@/app/dashboard/create/helpers";
import {
  isPovForm,
  showsTemplatePicker,
  type CreateCarouselFormState,
} from "@/app/dashboard/create/types";
import { SLIDE_DESIGNS } from "@/constants/slide-designs";
import { AutopilotDefaultSwitch } from "@/modules/studio-team";
import {
  CONTENT_MODES,
  IMAGE_PRESETS,
  POV_TEMPLATES,
} from "@/constants/create";

const sidebarCardStyle = {
  background: BG_CARD,
  border: "1px solid rgb(var(--rgb-fg) / 0.06)",
  borderRadius: "8px",
  padding: "20px",
};

export interface CreateSidebarProps {
  form: CreateCarouselFormState;
  onSubmit: () => void;
  isPending: boolean;
  error: string | null;
  /** Takes the place of the button once the carousel is created. */
  notice?: React.ReactNode;
}

function modeKey(form: CreateCarouselFormState): string {
  if (form.contentMode === CONTENT_MODES.POV_NEWS) {
    return "povNews";
  }
  return isPovForm(form) ? "pov" : "radar";
}

function useTemplateName(form: CreateCarouselFormState): string {
  const t = useTranslations("create.pov.formats");
  const tRadar = useTranslations("create.templates");
  if (!showsTemplatePicker(form)) {
    return "—";
  }
  if (!isPovForm(form)) {
    const radar = CREATE_TEMPLATES[form.selectedTemplate];
    return radar ? tRadar(`${radar.strategy}.name`) : "—";
  }
  const pov = POV_TEMPLATES[form.selectedTemplate];
  return pov ? t(`${pov.format}.name`) : "—";
}

function useDesignName(form: CreateCarouselFormState): string {
  const t = useTranslations("create.design.options");
  const design = SLIDE_DESIGNS.find((d) => d.value === form.visualTemplate);
  return design ? t(`${design.labelKey}.name`) : "—";
}

export function CreateSidebar({
  form,
  onSubmit,
  isPending,
  error,
  notice,
}: Readonly<CreateSidebarProps>): React.ReactElement {
  const t = useTranslations("create");
  const templateName = useTemplateName(form);
  const designName = useDesignName(form);
  const preset = IMAGE_PRESETS.find((p) => p.value === form.imagePreset);

  const summaryRows = [
    { label: t("mode.summaryLabel"), value: t(`mode.${modeKey(form)}.name`) },
    { label: t("design.title"), value: designName },
    { label: t("summary.template"), value: templateName },
    { label: t("summary.theme"), value: form.theme },
    {
      label: t("summary.imagePreset"),
      value: preset ? t(preset.labelKey) : form.imagePreset,
    },
    { label: t("summary.topic"), value: form.topic.trim() || "—" },
    { label: t("summary.status"), value: t("status.draft"), badge: true },
  ] as const;

  return (
    <div
      style={{
        position: "sticky",
        top: "84px",
        alignSelf: "start",
        display: "flex",
        flexDirection: "column",
        gap: "16px",
      }}
    >
      <div style={sidebarCardStyle}>
        <h3 style={{ fontSize: "14px", fontWeight: 700, marginBottom: "12px" }}>
          {t("summary.title")}
        </h3>
        {summaryRows.map((row) => (
          <div
            key={row.label}
            style={{
              display: "flex",
              justifyContent: "space-between",
              padding: "8px 0",
              fontSize: "13px",
              borderBottom: "1px solid rgb(var(--rgb-fg) / 0.03)",
              gap: "12px",
            }}
          >
            <span style={{ color: TEXT_DIM }}>{row.label}</span>
            {"badge" in row ? (
              <span
                style={{
                  padding: "2px 6px",
                  borderRadius: "4px",
                  fontSize: "11px",
                  fontWeight: 600,
                  background: NEON_AMBER_DIM,
                  color: NEON_AMBER,
                }}
              >
                {row.value}
              </span>
            ) : (
              <span
                style={{
                  color: TEXT,
                  fontWeight: 600,
                  textAlign: "right",
                  maxWidth: "60%",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                }}
              >
                {row.value}
              </span>
            )}
          </div>
        ))}
      </div>

      <div style={sidebarCardStyle}>
        <AutopilotDefaultSwitch />
      </div>

      {error && (
        <p className="text-sm text-red-400" role="alert">
          {error}
        </p>
      )}

      {notice ?? (
        <button
          type="button"
          onClick={onSubmit}
          aria-busy={isPending}
          disabled={isPending || !canSubmitCreateForm(form)}
          style={{
            width: "100%",
            padding: "12px",
            borderRadius: "6px",
            border: "none",
            background: CYAN_GRADIENT,
            color: BG_DEEP,
            fontSize: "13px",
            fontWeight: 700,
            cursor: isPending ? "wait" : "pointer",
            opacity: isPending ? 0.7 : 1,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "8px",
            fontFamily: "inherit",
          }}
        >
          {isPending ? <NeonSpinner size="sm" aria-hidden="true" /> : null}
          {t("form.startCarousel")}
        </button>
      )}
    </div>
  );
}
