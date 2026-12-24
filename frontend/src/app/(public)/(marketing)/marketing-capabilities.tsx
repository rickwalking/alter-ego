import { MarketingSection } from "@/app/(public)/(marketing)/marketing-section";
import type { MarketingSectionTextProps } from "@/app/(public)/(marketing)/types";

const CAPABILITIES = [
  "documents",
  "agents",
  "product",
  "tests",
  "tracking",
  "backend",
] as const;

const TECHNOLOGIES = [
  {
    group: "ai",
    names: [
      "LangGraph",
      "LangChain",
      "RAG",
      "OpenSearch",
      "pgvector",
      "Pinecone",
      "Langfuse",
    ],
  },
  {
    group: "backend",
    names: ["Python", "FastAPI", "Node.js", "PostgreSQL", "Redis"],
  },
  { group: "frontend", names: ["TypeScript", "React", "Next.js", "Angular"] },
  { group: "cloud", names: ["AWS", "Kubernetes", "Docker", "Terraform"] },
] as const;

/** What I can build, one card for each capability. */
export function MarketingCapabilities({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <MarketingSection title={t("capabilities.title")}>
      <ul className="grid list-none grid-cols-1 gap-4 p-0 min-[640px]:grid-cols-2 min-[900px]:grid-cols-3">
        {CAPABILITIES.map((id) => (
          <li
            key={id}
            className="min-w-0 rounded-lg border border-neon-card-border bg-bg-card p-6"
          >
            <h3 className="font-bold text-text-primary">
              {t(`capabilities.items.${id}.name`)}
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-text-muted">
              {t(`capabilities.items.${id}.text`)}
            </p>
          </li>
        ))}
      </ul>
    </MarketingSection>
  );
}

/** The technologies I work with, in four groups. */
export function MarketingTechnologies({
  t,
}: Readonly<MarketingSectionTextProps>): React.ReactElement {
  return (
    <MarketingSection title={t("technologies.title")}>
      <div className="grid grid-cols-1 gap-8 min-[640px]:grid-cols-2 min-[900px]:grid-cols-4">
        {TECHNOLOGIES.map(({ group, names }) => (
          <div key={group} className="min-w-0">
            <h3 className="text-sm font-bold text-text-primary">
              {t(`technologies.groups.${group}`)}
            </h3>
            <ul className="mt-3 flex list-none flex-wrap gap-2 p-0">
              {names.map((name) => (
                <li
                  key={name}
                  className="rounded border border-[rgba(10,197,168,0.15)] bg-[rgba(10,197,168,0.1)] px-3 py-1 font-mono text-xs text-neon-teal"
                >
                  {name}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </MarketingSection>
  );
}
