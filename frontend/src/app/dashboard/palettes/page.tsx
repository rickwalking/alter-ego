"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { NEON_RED } from "@/constants/neon";
import { ApiError } from "@/lib/api-client";
import {
  useArchivePalette,
  useCreatePalette,
  usePaletteCatalog,
  useUpdatePalette,
} from "@/modules/palette";
import type {
  CustomPalette,
  PaletteCreateRequest,
  RootPalette,
} from "@/schemas/palette";
import { PaletteCard } from "./palette-card";
import { PaletteFormModal } from "./palette-form-modal";
import { PALETTE_GRID_CLASS } from "./constants";
import { PalettesEmptyState } from "./palettes-empty-state";
import { PalettesSkeleton } from "./palettes-skeleton";

const PAGE_FONT_FAMILY = "Inter, system-ui, sans-serif";

type FormTarget = { kind: "create" } | { kind: "edit"; palette: CustomPalette };

function rootLabel(root: RootPalette, locale: string): string {
  return locale === "pt" ? root.label_pt : root.label_en;
}

/** Map a save failure to its i18n key (409 duplicate / 422 invalid / generic). */
function errorKey(err: unknown): string {
  if (err instanceof ApiError && err.status === 409) return "error.duplicate";
  if (err instanceof ApiError && err.status === 422) return "error.invalid";
  return "error.generic";
}

interface TargetPaletteFormProps {
  target: FormTarget | null;
  onClose: () => void;
  onSave: (request: PaletteCreateRequest) => void;
  isPending: boolean;
  serverError: string | null;
}

/** The create/edit modal for the current target (nothing when closed). */
function TargetPaletteForm({
  target,
  onClose,
  onSave,
  isPending,
  serverError,
}: Readonly<TargetPaletteFormProps>): React.ReactElement | null {
  if (!target) {
    return null;
  }
  const editing = target.kind === "edit" ? target.palette : undefined;
  return (
    <PaletteFormModal
      key={editing?.id ?? "create"}
      palette={editing}
      onClose={onClose}
      onSave={onSave}
      isPending={isPending}
      serverError={serverError}
    />
  );
}

export default function PalettesPage(): React.ReactElement {
  const t = useTranslations("palettes");
  const locale = useLocale();
  const { data, isLoading, error } = usePaletteCatalog();
  const createPalette = useCreatePalette();
  const updatePalette = useUpdatePalette();
  const archivePalette = useArchivePalette();
  const [target, setTarget] = useState<FormTarget | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);

  const closeForm = (): void => {
    setTarget(null);
    setServerError(null);
  };

  const handleSave = (request: PaletteCreateRequest): void => {
    setServerError(null);
    const onError = (err: unknown): void => setServerError(t(errorKey(err)));
    if (target?.kind === "edit") {
      updatePalette.mutate(
        { id: target.palette.id, data: request },
        { onSuccess: closeForm, onError },
      );
      return;
    }
    createPalette.mutate(request, { onSuccess: closeForm, onError });
  };

  const isSaving = createPalette.isPending || updatePalette.isPending;

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: PAGE_FONT_FAMILY }}
    >
      <NeonTopBar
        title={t("title")}
        breadcrumb={[{ label: t("breadcrumb") }]}
        actions={
          <NeonButton
            variant="primary"
            size="sm"
            onClick={() => setTarget({ kind: "create" })}
          >
            {t("action.new")}
          </NeonButton>
        }
      />

      <div className="page-content px-4 py-6 md:px-8">
        {isLoading && <PalettesSkeleton />}
        {error && (
          <p
            role="alert"
            className="text-center py-8"
            style={{ color: NEON_RED }}
          >
            {t("error.load")}
          </p>
        )}
        {archivePalette.isError && (
          <p
            role="alert"
            className="text-center py-2"
            style={{ color: NEON_RED }}
          >
            {t("error.generic")}
          </p>
        )}

        {data && (
          <div className="flex flex-col gap-8">
            <section className="flex flex-col gap-3">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-text-muted">
                {t("section.custom")}
              </h2>
              {data.custom.length === 0 ? (
                <PalettesEmptyState
                  onCreate={() => setTarget({ kind: "create" })}
                />
              ) : (
                <div className={PALETTE_GRID_CLASS}>
                  {data.custom.map((palette) => (
                    <PaletteCard
                      key={palette.id}
                      name={palette.name}
                      primary={palette.primary}
                      accent={palette.accent}
                      background={palette.background}
                      mode={palette.mode}
                      keywords={palette.keywords}
                      isRoot={false}
                      onEdit={() => setTarget({ kind: "edit", palette })}
                      archiveBlocked={archivePalette.isPending}
                      onArchive={() => archivePalette.mutate(palette.id)}
                      isArchiving={
                        archivePalette.isPending &&
                        archivePalette.variables === palette.id
                      }
                    />
                  ))}
                </div>
              )}
            </section>

            <section className="flex flex-col gap-3">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-text-muted">
                {t("section.roots")}
              </h2>
              <div className={PALETTE_GRID_CLASS}>
                {data.roots.map((root) => (
                  <PaletteCard
                    key={root.key}
                    name={rootLabel(root, locale)}
                    primary={root.primary}
                    accent={root.accent}
                    background={root.background}
                    mode={root.mode}
                    isRoot
                  />
                ))}
              </div>
            </section>
          </div>
        )}
      </div>

      <TargetPaletteForm
        target={target}
        onClose={closeForm}
        onSave={handleSave}
        isPending={isSaving}
        serverError={serverError}
      />
    </div>
  );
}
