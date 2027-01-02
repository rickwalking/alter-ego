"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import { PROOF_KINDS, proofProblem } from "../refusals";
import type { ProofFieldProps } from "../types";

/** The file that shows the insurer's approval, looked at before it is sent. */
export function ProofField({
  file,
  onChange,
}: Readonly<ProofFieldProps>): React.ReactElement {
  const t = useTranslations("companyInstagram.proof");
  const problems = useTranslations("companyInstagram.problems");
  const id = useId();
  const [problem, setProblem] = useState<string | null>(null);
  const choose = (chosen: File): void => {
    const found = proofProblem(chosen);
    setProblem(found);
    onChange(found === null ? chosen : null);
  };
  return (
    <div className="flex flex-col items-start gap-2 text-sm">
      <span id={`${id}-label`}>{t("label")}</span>
      <label className="relative inline-flex min-h-11 cursor-pointer items-center rounded-md border border-neon-cyan px-4 font-semibold text-neon-cyan focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-neon-cyan hover:bg-neon-cyan-dim">
        <span id={`${id}-button`}>{t(file ? "change" : "choose")}</span>
        <input
          type="file"
          accept={PROOF_KINDS.join(",")}
          aria-labelledby={`${id}-label ${id}-button`}
          aria-describedby={`${id}-hint`}
          className="sr-only"
          onChange={({ target }) => {
            const chosen = target.files?.[0];
            target.value = "";
            if (chosen) choose(chosen);
          }}
        />
      </label>
      <p role="status" className="max-w-full break-words">
        {file?.name}
      </p>
      {problem && (
        <p role="alert" className="text-neon-red">
          {problems(problem)}
        </p>
      )}
      <div id={`${id}-hint`} className="flex flex-col gap-1 text-text-muted">
        <p>{t("accepts")}</p>
        <p>{t("privacy")}</p>
      </div>
    </div>
  );
}
