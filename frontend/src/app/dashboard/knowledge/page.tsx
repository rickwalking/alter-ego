"use client";

import { useTranslations } from "next-intl";
import { useDeployment } from "@/components/providers";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { CompanyKnowledge, KnowledgeBaseInterface } from "@/modules/knowledge";

/** The owner's knowledge base, or the documents of the company at work. */
export default function KnowledgePage(): React.ReactElement {
  const t = useTranslations("knowledge");
  const { company } = useDeployment();

  return (
    <div className="flex min-h-full flex-col">
      <NeonTopBar title={t("title", { defaultValue: "Knowledge Base" })} />
      {company === null ? <KnowledgeBaseInterface /> : <CompanyKnowledge />}
    </div>
  );
}
