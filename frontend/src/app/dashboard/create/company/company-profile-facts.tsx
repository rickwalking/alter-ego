import { useTranslations } from "next-intl";
import { STUDIO_DESIGN, type SlideDesign } from "@/constants/slide-designs";
import type { BusinessProfile } from "@/schemas/business-profile";

const LIFE_INSURANCE_RULES = "life_insurance/v1";
const ETIQUETA_TEMPLATE = "etiqueta";

type Translate = ReturnType<typeof useTranslations>;

function sources(profile: BusinessProfile, t: Translate): string {
  const domains = profile.source_domains.join(", ");
  const where = domains || t("facts.anySource");
  return profile.citation_required
    ? t("facts.cited", { domains: where })
    : where;
}

function blocks(profile: BusinessProfile, t: Translate): string {
  const rules = [
    profile.compliance === LIFE_INSURANCE_RULES && t("facts.lifeInsurance"),
    profile.blocks_slop && t("facts.slop"),
  ].filter((rule) => rule !== false);
  return rules.join(" ") || t("facts.noBlocks");
}

function visual(profile: BusinessProfile, t: Translate): string {
  const fonts = profile.fonts.join(", ");
  return profile.template === ETIQUETA_TEMPLATE
    ? t("facts.etiqueta", { fonts })
    : profile.template;
}

/** What the profile decides for every carousel, so the operator need not ask. */
export function CompanyProfileFacts({
  profile,
  design,
}: Readonly<{
  profile: BusinessProfile;
  design: SlideDesign;
}>): React.ReactElement {
  const t = useTranslations("companyCreate");
  const facts = [
    {
      name: t("facts.voiceLabel"),
      value: t(`facts.voice.${profile.voice_mode}`, {
        name: profile.persona_name,
      }),
    },
    { name: t("facts.sourcesLabel"), value: sources(profile, t) },
    { name: t("facts.blocksLabel"), value: blocks(profile, t) },
    ...(design === STUDIO_DESIGN
      ? [{ name: t("facts.visualLabel"), value: visual(profile, t) }]
      : []),
    { name: t("facts.fixedLabel"), value: t("facts.fixed") },
  ];
  return (
    <section
      aria-labelledby="company-facts"
      className="border-t border-[var(--color-border)] pt-6"
    >
      <h2 id="company-facts" className="text-sm font-semibold">
        {t("facts.title")}
      </h2>
      <dl className="mt-3 grid gap-x-4 gap-y-3 text-sm sm:grid-cols-[110px_1fr]">
        {facts.map((fact) => (
          <div key={fact.name} className="sm:contents">
            <dt className="text-text-muted">{fact.name}</dt>
            <dd>{fact.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
