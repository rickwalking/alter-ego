"use client";

import { useTranslations } from "next-intl";
import { useDeployment, usePersonalDeployment } from "@/components/providers";
import { usePublicationAllowed } from "@/modules/business-profile";
import {
  CarouselInstagramBlock,
  ChannelBlock,
  FilesBlock,
  InstagramBlock,
  LinkedInBlock,
  RegenerateStrategySection,
  SiteBlock,
} from "@/modules/publishing";
import { resolveRubricScores } from "@/app/dashboard/create/workspace/create-phase-review-helpers";
import { isApproved, offersRadarTemplates } from "./readiness";
import { approvalReason } from "./rubric-scores";
import { SideHeading } from "./side-heading";
import type { ReviewPageData } from "./use-review-page";

interface ReviewChannelsProps {
  page: ReviewPageData;
}

interface FilesProps extends ReviewChannelsProps {
  main: boolean;
}

function Files({ page, main }: Readonly<FilesProps>): React.JSX.Element {
  const { project, files, refreshAll } = page;
  return (
    <FilesBlock
      projectId={project.id}
      title={files.title}
      slideUrls={files.slides.map((slide) => slide.url)}
      pdfHrefs={files.pdfHrefs}
      main={main}
      onRebuilt={page.onRebuilt}
      onStale={() => void refreshAll()}
    >
      {offersRadarTemplates(project) ? (
        <RegenerateStrategySection project={project} projectId={project.id} />
      ) : null}
    </FilesBlock>
  );
}

/** Where a carousel of a studio that may publish goes. */
function Channels({ page }: Readonly<ReviewChannelsProps>): React.JSX.Element {
  const { project, workflow, texts, language, files, refreshAll } = page;
  const hasLinkedIn = usePersonalDeployment();
  const approved = isApproved(workflow.state);
  const { saved } = texts.editor;
  const isPublic = project.is_public === true;
  return (
    <>
      {approved ? (
        <InstagramBlock
          projectId={project.id}
          caption={saved.caption}
          slideCount={files.slides.length}
          unsaved={texts.waiting}
          onPublished={refreshAll}
        />
      ) : null}
      {hasLinkedIn ? (
        <LinkedInBlock
          text={language === "pt" ? saved.linkedinPt : saved.linkedinEn}
          language={language}
          pdfHref={files.pdfHrefs[language]}
          unsaved={texts.waiting}
        />
      ) : null}
      {approved || isPublic ? (
        <SiteBlock
          projectId={project.id}
          isPublic={isPublic}
          mayPublish={approved}
          unsaved={texts.waiting}
          onChanged={refreshAll}
        />
      ) : null}
      <Files page={page} main={false} />
    </>
  );
}

interface ReviewChannelsPartProps extends ReviewChannelsProps {
  ref: React.Ref<HTMLElement>;
}

/** The approved carousel: where it goes, or its files where nothing is published. */
export function ReviewChannels({
  page,
  ref,
}: Readonly<ReviewChannelsPartProps>): React.JSX.Element {
  const t = useTranslations("reviewPage.channels");
  const allowed = usePublicationAllowed();
  const { company } = useDeployment();
  const { state } = page.workflow;
  const files = page.waitingFiles === "owed" ? "filesOld" : "filesReady";
  const reason = state ? approvalReason(resolveRubricScores(state)) : "";
  return (
    <section
      ref={ref}
      aria-label={t("title")}
      tabIndex={-1}
      className="scroll-mt-20 space-y-5 outline-none"
    >
      <SideHeading
        title={state ? "approved" : "ready"}
        line={t(allowed ? "choose" : files)}
      />
      {reason ? <p className="text-sm">{t("reason", { reason })}</p> : null}
      {page.texts.waiting ? (
        <p role="status" className="text-sm text-neon-amber">
          {t("textsWait")}
        </p>
      ) : null}
      {allowed ? (
        <Channels page={page} />
      ) : (
        <>
          <Files page={page} main />
          {company === null ? (
            <ChannelBlock title={t("off.title")}>
              <p className="text-sm text-text-muted">{t("off.body")}</p>
            </ChannelBlock>
          ) : (
            <CarouselInstagramBlock
              projectId={page.project.id}
              unsaved={page.texts.waiting}
              cover={page.cover}
              caption={page.texts.editor.saved.caption}
            />
          )}
        </>
      )}
      <p className="text-sm text-text-muted">
        {t(allowed ? "changedMind" : "changedMindFiles")}
      </p>
    </section>
  );
}
