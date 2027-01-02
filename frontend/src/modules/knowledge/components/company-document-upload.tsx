"use client";

import { useEffect, useRef, useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import { NeonLabel } from "@/components/atoms/neon-label";
import { BYTES_PER_MB, isAllowedUploadFile } from "./file-upload-checks";
import { useFilePick } from "../hooks/use-file-pick";
import { useSendCompanyDocument } from "../hooks/use-company-documents";
import { refusalKey } from "./company-document-refusal";
import { UploadDropZone } from "./file-upload-drop-zone";
import { UploadErrorNotice } from "./file-upload-parts";
import type { CompanyDocumentUploadProps } from "./types";

const TITLE_ID = "company-document-title";
const MAX_TITLE = 120;

function useDocumentToSend(onSent: (title: string) => void) {
  const [title, setTitle] = useState("");
  const pick = useFilePick(title, setTitle);
  const upload = useSendCompanyDocument();
  const { setSelectedFile, selectedFile: file } = pick;
  const clearFile = (): void => {
    setSelectedFile(null);
    setTitle("");
    upload.reset();
  };
  const send = (): void => {
    if (!file) return;
    upload.mutate(
      { file, title: title.trim().slice(0, MAX_TITLE) },
      {
        onSuccess: (made) => {
          clearFile();
          onSent(made.title);
        },
      },
    );
  };
  return { ...pick, title, setTitle, upload, clearFile, send };
}

/** A file, its name, and what came of sending it. */
export function CompanyDocumentUpload({
  limits,
  onSent,
}: Readonly<CompanyDocumentUploadProps>): React.ReactElement {
  const t = useTranslations("knowledge.company");
  const form = useDocumentToSend(onSent);
  const { upload, selectedFile: file } = form;
  const sendRef = useRef<HTMLButtonElement>(null);
  const isTypeValid = isAllowedUploadFile(file);
  const isTooLarge =
    file !== null && file.size > limits.megabytes * BYTES_PER_MB;
  const refusal = isTooLarge ? "tooLarge" : refusalKey(upload.error);

  useEffect(() => {
    if (upload.isError) sendRef.current?.focus();
  }, [upload.isError]);

  return (
    <section aria-label={t("send")} className="flex flex-col gap-4">
      <UploadDropZone
        form={form}
        typeValid={isTypeValid}
        supports={t("supports", limits)}
      />
      {file ? (
        <div className="space-y-2">
          <NeonLabel htmlFor={TITLE_ID}>{t("name")}</NeonLabel>
          <NeonInput
            id={TITLE_ID}
            value={form.title}
            maxLength={MAX_TITLE}
            onChange={(event) => form.setTitle(event.target.value)}
            disabled={upload.isPending}
          />
        </div>
      ) : null}
      {upload.isError || isTooLarge ? (
        <UploadErrorNotice message={t(`refused.${refusal}`, limits)} />
      ) : null}
      {upload.isPending ? (
        <p role="status" className="text-sm text-text-muted">
          {t("reading")}
        </p>
      ) : null}
      {file ? (
        <NeonButton
          ref={sendRef}
          className="min-h-11 self-start"
          onClick={form.send}
          loading={upload.isPending}
          disabled={!isTypeValid || isTooLarge}
        >
          {t("send")}
        </NeonButton>
      ) : null}
    </section>
  );
}
