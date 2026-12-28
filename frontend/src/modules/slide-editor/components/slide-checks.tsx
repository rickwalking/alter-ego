"use client";

import { useTranslations } from "next-intl";
import type { SlideIssue } from "@/schemas/slide-editor";
import { STAGE } from "../constants";
import { useIssueText } from "../hooks/use-issue-text";
import { useReadability } from "../hooks/use-readability";
import { useTextName } from "../hooks/use-text-name";
import { issuesOf } from "../lib/issues";
import type { EditorPartProps, EditorView, IssueRowProps } from "../types";

function IssueRow({
  issue,
  onOpen,
}: Readonly<IssueRowProps>): React.ReactElement {
  const t = useTranslations("slideEditor.checks");
  const textOf = useIssueText();
  const nameOf = useTextName();
  const { locale, field } = issue;
  const place = [locale?.toUpperCase(), field ? nameOf(field) : null]
    .filter(Boolean)
    .join(" · ");
  return (
    <li className="text-sm">
      {place ? (
        <span className="block text-xs text-text-muted">{place}</span>
      ) : null}
      <span className={issue.blocking ? "text-neon-amber" : undefined}>
        {textOf(issue)}
      </span>
      {onOpen ? (
        <button
          type="button"
          className="block min-h-8 text-neon-cyan underline underline-offset-4"
          onClick={onOpen}
        >
          {t("open")}
        </button>
      ) : null}
    </li>
  );
}

function titleOf({ editing, slide }: EditorView): string {
  if (editing.server.stage === STAGE.FINISHED) {
    return "titleFinished";
  }
  return slide.approved ? "titleApproved" : "title";
}

/** What the checks say about the slide, before it is approved. */
export function SlideChecks({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.checks");
  const { slide } = view;
  const readability = useReadability(view);
  if (view.version) {
    return null;
  }
  const issues = issuesOf(view.editing, slide.index, readability.issues);
  const openerOf = ({ locale, field }: SlideIssue): (() => void) | null => {
    if (!locale || !field || slide.texts[locale]?.[field] === undefined) {
      return null;
    }
    return () => {
      view.setLanguage(locale);
      view.select(field);
    };
  };
  return (
    <section aria-labelledby="slide-editor-checks">
      <h2 id="slide-editor-checks" className="text-base font-semibold">
        {t(titleOf(view))}
      </h2>
      {issues.length === 0 ? (
        <p className="mt-1 text-sm text-text-muted">
          {t(readability.checking ? "checking" : "none")}
        </p>
      ) : (
        <ul className="mt-2 flex flex-col gap-3">
          {issues.map((issue, at) => (
            <IssueRow
              key={[issue.code, issue.locale, issue.field, at].join(" ")}
              issue={issue}
              onOpen={openerOf(issue)}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
