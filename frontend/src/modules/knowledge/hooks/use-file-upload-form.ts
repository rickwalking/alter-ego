"use client";

import { useState } from "react";
import { useFilePick } from "./use-file-pick";
import { useUploadDocument } from "./use-upload";
import {
  DOCUMENT_SCOPE,
  type DocumentScopeChoice,
} from "@/constants/knowledge";
import type { FileUploadForm, UploadFields } from "./types";

/** Title, tags and scope of the upload, with a reset to their defaults. */
function useUploadFields(): UploadFields {
  const [title, setTitle] = useState("");
  const [tags, setTags] = useState("");
  const [scope, setScope] = useState<DocumentScopeChoice>(
    DOCUMENT_SCOPE.PERSONAL,
  );
  const reset = (): void => {
    setTitle("");
    setTags("");
    setScope(DOCUMENT_SCOPE.PERSONAL);
  };
  return { title, setTitle, tags, setTags, scope, setScope, reset };
}

export function useFileUploadForm(): FileUploadForm {
  const { reset, ...fields } = useUploadFields();
  const { title, setTitle, tags, scope } = fields;
  const [progress, setProgress] = useState(0);
  const upload = useUploadDocument();
  const { selectedFile, setSelectedFile, ...pick } = useFilePick(
    title,
    setTitle,
  );

  const submit = (onDone?: () => void): void => {
    if (!selectedFile) return;
    setProgress(0);
    upload.mutate(
      {
        file: selectedFile,
        title: title || selectedFile.name,
        tags,
        scope,
        onProgress: setProgress,
      },
      {
        onSuccess: () => {
          setSelectedFile(null);
          reset();
          setProgress(0);
          onDone?.();
        },
      },
    );
  };
  const clearFile = (): void => {
    setSelectedFile(null);
    setTitle("");
  };
  return {
    ...pick,
    ...fields,
    selectedFile,
    progress,
    clearFile,
    submit,
    upload,
  };
}
