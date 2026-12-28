"use client";

import { useTranslations } from "next-intl";
import { Container } from "@/components/layout";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { DocumentListSkeleton } from "@/modules/knowledge";

/** The knowledge page: its real title and words over the shape of the list. */
export default function KnowledgeLoading(): React.ReactElement {
  const t = useTranslations("knowledge");
  return (
    <div className="flex min-h-full flex-col">
      <NeonTopBar title={t("title")} />
      <Container className="py-8">
        <p className="mb-8 text-[var(--color-muted-foreground)]">
          {t("description")}
        </p>
        <DocumentListSkeleton withTabs />
      </Container>
    </div>
  );
}
