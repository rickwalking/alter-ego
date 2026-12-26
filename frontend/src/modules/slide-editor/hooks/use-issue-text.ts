import { useTranslations } from "next-intl";
import { useCallback } from "react";
import { useFieldErrorMessage } from "@/modules/editorial";
import type { SlideIssue } from "@/schemas/slide-editor";
import { OWN_ISSUE_CODES } from "../constants";
import { excerptOf } from "../lib/issues";

/** What a check found, in the language of the page. */
export function useIssueText(): (issue: SlideIssue) => string {
  const t = useTranslations("slideEditor.issues");
  const known = useFieldErrorMessage();
  return useCallback(
    (issue) =>
      OWN_ISSUE_CODES.has(issue.code)
        ? [t(issue.code), excerptOf(issue)].filter(Boolean).join(" ")
        : known(issue),
    [t, known],
  );
}
