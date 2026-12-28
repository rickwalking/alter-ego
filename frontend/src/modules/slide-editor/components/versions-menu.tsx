"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonModal } from "@/components/molecules/neon-modal";
import { SKELETON_SHADE, STILL_WHEN_ASKED } from "@/constants/loading-signs";
import { cn } from "@/lib/utils";
import type { SlideVersion } from "@/schemas/slide-editor";
import { readVersion, useSlideVersions } from "../hooks/use-slide-queries";
import type { VersionsMenuProps } from "../types";
import type { VersionRowProps } from "../types-parts";

const LINES = 3;

/** Holds the place of the list until it is read. */
function VersionLines(): React.ReactElement {
  const t = useTranslations("slideEditor.versions");
  return (
    <div role="status" className="space-y-3 py-2">
      <span className="sr-only">{t("loading")}</span>
      <NeonSkeleton count={LINES} className={cn("h-11", SKELETON_SHADE)} />
    </div>
  );
}

function VersionRow({
  version,
  opening,
  busy,
  onSee,
}: Readonly<VersionRowProps>): React.ReactElement {
  const t = useTranslations("slideEditor.versions");
  const when = new Intl.DateTimeFormat(useLocale(), {
    dateStyle: "medium",
    timeStyle: "medium",
  }).format(new Date(version.saved_at));
  const by = version.saved_by;
  return (
    <li className="flex items-center justify-between gap-3 py-2">
      <span className="min-w-0 text-sm">
        <span className="block">{when}</span>
        <span className="block truncate text-xs text-text-muted">
          {[t(version.kind), by].filter(Boolean).join(" · ")}
        </span>
      </span>
      <NeonButton
        variant="outline"
        className="h-11 shrink-0 lg:h-9"
        loading={opening}
        disabled={busy}
        aria-label={`${t("seeOf", { when })} (${t(version.kind)})`}
        onClick={onSee}
      >
        {t("see")}
      </NeonButton>
    </li>
  );
}

function VersionList({
  projectId,
  onVersion,
}: Readonly<VersionsMenuProps>): React.ReactElement {
  const t = useTranslations("slideEditor.versions");
  const { data, isError, isPending } = useSlideVersions(projectId);
  const [failed, setFailed] = useState(false);
  const [opening, setOpening] = useState<number | null>(null);
  const see = async ({ number }: SlideVersion): Promise<void> => {
    setFailed(false);
    setOpening(number);
    try {
      onVersion(await readVersion(projectId, number));
    } catch {
      setFailed(true);
    } finally {
      setOpening(null);
    }
  };
  return (
    <div className={STILL_WHEN_ASKED}>
      {isPending ? <VersionLines /> : null}
      {isError || failed ? (
        <p role="alert" className="text-sm text-neon-red">
          {t("failed")}
        </p>
      ) : null}
      {data?.length === 0 ? (
        <p className="text-sm text-text-muted">{t("none")}</p>
      ) : null}
      <ul className="divide-y divide-[var(--color-neon-card-border)]">
        {data?.map((version) => (
          <VersionRow
            key={version.number}
            version={version}
            opening={opening === version.number}
            busy={opening !== null}
            onSee={() => void see(version)}
          />
        ))}
      </ul>
    </div>
  );
}

/** The versions kept of these slides, to see one before it is put back. */
export function VersionsMenu({
  projectId,
  onVersion,
}: Readonly<VersionsMenuProps>): React.ReactElement {
  const t = useTranslations("slideEditor.versions");
  const [open, setOpen] = useState(false);
  const close = (): void => setOpen(false);
  return (
    <>
      <NeonButton
        variant="ghost"
        className="h-11 px-2 max-lg:order-1 lg:h-10 lg:px-3"
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        {t("title")}
      </NeonButton>
      <NeonModal
        open={open}
        onClose={close}
        title={t("title")}
        closeLabel={t("close")}
        footer={
          <div className="mt-4 flex justify-end">
            <NeonButton variant="ghost" onClick={close}>
              {t("close")}
            </NeonButton>
          </div>
        }
      >
        <VersionList
          projectId={projectId}
          onVersion={(version) => {
            close();
            onVersion(version);
          }}
        />
      </NeonModal>
    </>
  );
}
