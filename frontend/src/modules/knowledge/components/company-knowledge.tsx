"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { Container } from "@/components/layout";
import type { CompanyDocuments } from "@/schemas/company-documents";
import { useCompanyDocuments } from "../hooks/use-company-documents";
import { CompanyDocumentList } from "./company-document-list";
import { CompanyDocumentUpload } from "./company-document-upload";
import { DocumentListSkeleton } from "./document-list-skeleton";

/** Sending and the list; with all the documents that fit there is only the list. */
function Documents({
  items,
  limits,
}: Readonly<CompanyDocuments>): React.ReactElement {
  const t = useTranslations("knowledge.company");
  const [sent, setSent] = useState("");
  const isFull = items.length >= limits.documents;
  return (
    <div className="flex max-w-3xl flex-col gap-8">
      {isFull ? (
        <p role="note" className="text-sm">
          {t("full", { count: limits.documents })}
        </p>
      ) : (
        <CompanyDocumentUpload limits={limits} onSent={setSent} />
      )}
      <p role="status" className="text-sm empty:hidden">
        {sent && t("sent", { name: sent })}
      </p>
      <section aria-labelledby="company-documents">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[var(--color-border)] pb-2">
          <h2 id="company-documents" className="text-lg font-semibold">
            {t("list")}
          </h2>
          <p className="text-sm text-text-muted">
            {t("count", { count: items.length, most: limits.documents })}
          </p>
        </div>
        <CompanyDocumentList documents={items} />
      </section>
    </div>
  );
}

/** The documents of the company at work, which its carousels use as sources. */
export function CompanyKnowledge(): React.ReactElement {
  const t = useTranslations("knowledge.company");
  const { data, isPending, refetch } = useCompanyDocuments();
  let content: React.ReactElement;
  if (data) {
    content = <Documents {...data} />;
  } else if (isPending) {
    content = <DocumentListSkeleton />;
  } else {
    content = (
      <div role="alert" className="flex flex-col items-start gap-3">
        <p className="text-sm">{t("failed")}</p>
        <NeonButton className="min-h-11" onClick={() => void refetch()}>
          {t("retry")}
        </NeonButton>
      </div>
    );
  }
  return (
    <Container className="py-8">
      <div className="mb-8 flex max-w-[65ch] flex-col gap-2 text-sm text-text-muted">
        <p>{t("about")}</p>
        <p>{t("private")}</p>
        <p>{t("sentToAi")}</p>
        <p className="font-semibold text-text-primary">{t("noPersonalData")}</p>
        <p>{t("notOfficial")}</p>
      </div>
      {content}
    </Container>
  );
}
