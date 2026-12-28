"use client";

import { RotateCcw } from "lucide-react";
import { useTranslations } from "next-intl";

import { NeonButton } from "@/components/atoms/neon-button";
import { needsRetry } from "./document-state";
import { otherScope, scopeChoiceOf } from "./document-scope";
import { ScopeSwitch } from "./scope-parts";
import type {
  DocumentCardActionsProps,
  DocumentRetryButtonProps,
} from "./types";

/** Reprocess a failed or stuck document. */
function DocumentRetryButton({
  onRetry,
  retrying,
  retryFailed,
}: Readonly<DocumentRetryButtonProps>): React.ReactElement {
  const t = useTranslations("knowledge.document");
  return (
    <>
      {retryFailed && (
        <p
          role="alert"
          className="mb-2 text-xs text-[var(--color-destructive)]"
        >
          {t("retryFailed")}
        </p>
      )}
      <NeonButton
        size="sm"
        variant="outline"
        className="mb-3"
        loading={retrying}
        icon={<RotateCcw className="h-3.5 w-3.5" />}
        onClick={onRetry}
      >
        {retrying ? t("retrying") : t("retry")}
      </NeonButton>
    </>
  );
}

/** Retry (when the document needs it) and the scope switch of a card. */
export function DocumentCardActions({
  document,
  now,
  onRetry,
  retrying = false,
  retryFailed = false,
  onChangeScope,
  changingScope = false,
  scopeChangeFailed = false,
}: Readonly<DocumentCardActionsProps>): React.ReactElement {
  const choice = scopeChoiceOf(document.scope);
  return (
    <>
      {onRetry && needsRetry(document, now) && (
        <DocumentRetryButton
          onRetry={onRetry}
          retrying={retrying}
          retryFailed={retryFailed}
        />
      )}
      {onChangeScope && choice !== null && (
        <ScopeSwitch
          scope={choice}
          onSwitch={() => onChangeScope(otherScope(choice))}
          changing={changingScope}
          failed={scopeChangeFailed}
        />
      )}
    </>
  );
}
