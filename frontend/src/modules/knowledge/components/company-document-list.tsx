"use client";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { FileText } from "lucide-react";
import { NeonDeleteConfirm } from "@/components/molecules/neon-delete-confirm";
import { formatDate } from "@/lib/utils";
import type { CompanyDocument } from "@/schemas/company-documents";
import { useRemoveCompanyDocument } from "../hooks/use-company-documents";
import { DocumentDeleteButton } from "./document-delete-button";
import type { CompanyDocumentListProps } from "./types";

/** The name, the kind, the size, the day and the state of one document. */
function DocumentRow({
  document,
  onRemove,
}: Readonly<{
  document: CompanyDocument;
  onRemove: () => void;
}>): React.ReactElement {
  const t = useTranslations("knowledge.company");
  const locale = useLocale();
  const facts = [
    document.kind.toUpperCase(),
    ...(document.pages === null ? [] : [t("pages", { count: document.pages })]),
    formatDate(document.created_at, locale),
  ];
  return (
    <li className="flex items-start gap-3 border-b border-[var(--color-border)] py-4">
      <FileText
        className="mt-0.5 h-5 w-5 shrink-0 text-[var(--color-primary)]"
        aria-hidden="true"
      />
      <div className="min-w-0 flex-1">
        <h3 className="break-words font-semibold">{document.title}</h3>
        <p className="mt-1 text-sm text-text-muted">{facts.join(" · ")}</p>
        <p className="mt-1 text-sm text-success">{t(document.state)}</p>
      </div>
      <DocumentDeleteButton
        title={document.title}
        deleting={false}
        blocked={false}
        onDelete={onRemove}
        className="flex h-11 w-11 items-center justify-center"
      />
    </li>
  );
}

/** The documents of the company, and the question before one is removed. */
export function CompanyDocumentList({
  documents,
}: Readonly<CompanyDocumentListProps>): React.ReactElement {
  const t = useTranslations("knowledge.company");
  const confirmT = useTranslations("knowledge.company.remove");
  const [leaving, setLeaving] = useState<CompanyDocument | null>(null);
  const remove = useRemoveCompanyDocument();
  if (documents.length === 0) {
    return (
      <div className="py-6">
        <h3 className="font-semibold">{t("emptyTitle")}</h3>
        <p className="mt-1 max-w-[60ch] text-sm text-text-muted">
          {t("emptyHint")}
        </p>
      </div>
    );
  }
  return (
    <>
      <ul>
        {documents.map((document) => (
          <DocumentRow
            key={document.id}
            document={document}
            onRemove={() => setLeaving(document)}
          />
        ))}
      </ul>
      {leaving ? (
        <NeonDeleteConfirm
          t={confirmT}
          name={leaving.title}
          onConfirm={async () => {
            await remove.mutateAsync(leaving.id);
            setLeaving(null);
          }}
          onClose={() => setLeaving(null)}
        />
      ) : null}
    </>
  );
}
