"use client";

import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import {
  FAILED_CARD_STYLE,
  FAILED_CARD_HEADER_STYLE,
  FAILED_CARD_DOT_STYLE,
  FAILED_CARD_PHASE_LABEL_KEY,
  FAILED_CARD_COLORS,
} from "@/modules/editorial/workspace/constants";
import type {
  ErrorDetailProps,
  FailureTitleProps,
  PhaseFailedProps,
  PicturesFailedProps,
  StartOverProps,
  WorkflowFailedCardProps,
} from "./types";

const { NEON_RED, TEXT, TEXT_DIM } = FAILED_CARD_COLORS;

/** Which step broke. */
function PhaseFailed({
  currentPhase,
}: Readonly<PhaseFailedProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  const workflowText = useTranslations("editorialWorkflow");
  const key = FAILED_CARD_PHASE_LABEL_KEY[currentPhase];
  const phase = key ? workflowText(key) : currentPhase;
  return (
    <>
      <p style={{ color: TEXT, fontSize: "13px", margin: "0 0 4px 0" }}>
        {t("phaseLabel", { phase })}
      </p>
      <p style={{ color: TEXT_DIM, fontSize: "13px", margin: "0 0 4px 0" }}>
        {t("description", { phase })}
      </p>
    </>
  );
}

/** Which slides have no picture, and what a new try leaves alone. */
function PicturesFailed({
  slides,
  canTryAgain,
}: Readonly<PicturesFailedProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  return (
    <p style={{ color: TEXT, fontSize: "13px", margin: "0 0 12px 0" }}>
      {t("pictures", { count: slides.length, slides: slides.join(", ") })}
      {canTryAgain ? ` ${t("picturesAgain")}` : null}
    </p>
  );
}

/** What the server said about the failure. */
function ErrorDetail({
  message,
}: Readonly<ErrorDetailProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  return (
    <>
      <p
        style={{
          color: TEXT_DIM,
          fontSize: "12px",
          margin: "12px 0 4px 0",
          fontWeight: 600,
        }}
      >
        {t("errorDetail")}
      </p>
      <pre
        style={{
          color: TEXT_DIM,
          fontSize: "12px",
          margin: "0 0 16px 0",
          padding: "8px 12px",
          background: "rgb(var(--rgb-fg) / 0.03)",
          borderRadius: "4px",
          overflowX: "auto",
          whiteSpace: "pre-wrap",
          wordBreak: "break-word",
        }}
      >
        {message}
      </pre>
    </>
  );
}

/** Make the whole carousel again; what was done is lost. */
function StartOver({
  label,
  isPrimary,
  isRunning,
  disabled = false,
  onStart,
}: Readonly<StartOverProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  return (
    <NeonButton
      size="sm"
      variant={isPrimary ? "primary" : "secondary"}
      disabled={isRunning || disabled}
      onClick={onStart}
    >
      {isRunning ? (
        <span className="inline-flex items-center gap-1.5">
          <NeonSpinner />
          {t("retrying")}
        </span>
      ) : (
        (label ?? t("retryButton"))
      )}
    </NeonButton>
  );
}

/** Says that the page looks for another way than starting over. */
function LookingForAnotherWay(): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  return (
    <p role="status" style={{ color: TEXT_DIM, fontSize: "13px" }}>
      {t("checking")}
    </p>
  );
}

/** The name of the failure. */
function FailureTitle({
  pictures,
}: Readonly<FailureTitleProps>): React.ReactElement {
  const t = useTranslations("editorialWorkflow.failed");
  return (
    <div style={FAILED_CARD_HEADER_STYLE}>
      <div style={FAILED_CARD_DOT_STYLE} />
      <span style={{ color: NEON_RED, fontWeight: 700, fontSize: "15px" }}>
        {pictures > 0
          ? t("picturesTitle", { count: pictures })
          : t("genericLabel")}
      </span>
    </div>
  );
}

const NO_SLIDES: number[] = [];

export function WorkflowFailedCard({
  currentPhase,
  errorMessage,
  onRetry,
  isRetrying,
  recoveryAction,
  restartLabel,
  restartDisabled,
  checkingRecovery = false,
  slidesWithoutPicture: slides = NO_SLIDES,
}: Readonly<WorkflowFailedCardProps>): React.ReactElement {
  const isPictures = slides.length > 0;
  const looking = checkingRecovery && !isRetrying;
  return (
    <div style={FAILED_CARD_STYLE} role="alert">
      <FailureTitle pictures={slides.length} />
      {isPictures ? (
        <PicturesFailed slides={slides} canTryAgain={Boolean(recoveryAction)} />
      ) : (
        <PhaseFailed currentPhase={currentPhase} />
      )}
      {errorMessage ? <ErrorDetail message={errorMessage} /> : null}
      <div className="flex flex-wrap items-start gap-3">
        {recoveryAction ?? (looking ? <LookingForAnotherWay /> : null)}
        {looking ? null : (
          <StartOver
            label={restartLabel}
            isPrimary={!recoveryAction && !isPictures}
            isRunning={isRetrying}
            disabled={restartDisabled}
            onStart={onRetry}
          />
        )}
      </div>
    </div>
  );
}
