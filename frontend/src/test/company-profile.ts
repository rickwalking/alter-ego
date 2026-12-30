import type { BusinessProfile } from "@/schemas/business-profile";

/** `GET /api/business-profile` of the insurance deployment. */
export const INSURANCE_PROFILE: BusinessProfile = {
  key: "seguros-de-vida",
  display_name: "Seguros de Vida",
  status: "draft",
  modes: ["educational", "news_analysis", "curiosities"],
  default_mode: "educational",
  voice_mode: "institutional",
  persona_name: "Seguros de Vida",
  audience: "Adultos com seguro de vida",
  source_domains: ["planalto.gov.br", "susep.gov.br"],
  citation_required: true,
  compliance: "life_insurance/v1",
  blocks_slop: true,
  template: "etiqueta",
  fonts: ["Gabarito", "Gochi Hand"],
  publication_enabled: false,
};
