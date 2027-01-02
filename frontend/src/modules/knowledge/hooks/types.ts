import type { UseMutationResult } from "@tanstack/react-query";
import type { DocumentUploadResponse } from "@/schemas/knowledge";
import type { DocumentScopeChoice } from "@/constants/knowledge";
/** Input of the document upload mutation. */
export interface UploadDocumentInput {
  file: File;
  title?: string;
  tags?: string;
  /** Pessoal (default) or Público. */
  scope?: DocumentScopeChoice;
  onProgress?: (progress: number) => void;
}

/** What a company sends: a file, and the name to list it with. */
export interface NewCompanyDocument {
  file: File;
  title: string;
}

/** State + handlers of the knowledge upload form. */
export interface FileUploadForm {
  isDragging: boolean;
  selectedFile: File | null;
  title: string;
  setTitle: (value: string) => void;
  tags: string;
  setTags: (value: string) => void;
  scope: DocumentScopeChoice;
  setScope: (value: DocumentScopeChoice) => void;
  progress: number;
  clearFile: () => void;
  dropZone: {
    onDragOver: (e: React.DragEvent) => void;
    onDragLeave: (e: React.DragEvent) => void;
    onDrop: (e: React.DragEvent) => void;
  };
  onFileInput: (e: React.ChangeEvent<HTMLInputElement>) => void;
  submit: (onDone?: () => void) => void;
  upload: UseMutationResult<DocumentUploadResponse, Error, UploadDocumentInput>;
}

/** The file-selection half of the upload form. */
export type FilePick = Pick<
  FileUploadForm,
  "isDragging" | "selectedFile" | "dropZone" | "onFileInput"
> & { setSelectedFile: (file: File | null) => void };

/** Per-document retry state of the knowledge list. */
export interface DocumentRetries {
  /** Ids whose reprocess request is in flight. */
  retryingIds: ReadonlySet<string>;
  /** Ids whose last reprocess request failed. */
  retryFailedIds: ReadonlySet<string>;
  retry: (id: string) => void;
}

/** Input of the document scope-change mutation. */
export interface ChangeDocumentScopeInput {
  id: string;
  scope: DocumentScopeChoice;
}

/** Scope-change state of the knowledge list. */
export interface DocumentScopeChange {
  changeScope: (id: string, scope: DocumentScopeChoice) => void;
  /** Ids whose scope change is in flight. */
  changingScopeIds: ReadonlySet<string>;
  /** Ids whose last scope change failed. */
  scopeChangeFailedIds: ReadonlySet<string>;
}

/** The typed fields of the upload form and their reset. */
export type UploadFields = Pick<
  FileUploadForm,
  "title" | "setTitle" | "tags" | "setTags" | "scope" | "setScope"
> & { reset: () => void };
