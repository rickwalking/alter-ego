import { useTranslations } from "next-intl";
import type { RefusedText } from "@/schemas/company-instagram";
import type { InsuredProps } from "../types";

const POSTS: Readonly<Record<string, "caption" | "linkedinPt" | "linkedinEn">> =
  {
    caption: "caption",
    linkedin_post_pt: "linkedinPt",
    linkedin_post_en: "linkedinEn",
  };

/** Every text the rules refuse, with where it stands. */
export function RefusedTexts({
  insured,
}: Readonly<InsuredProps>): React.ReactElement | null {
  const t = useTranslations("companyInstagram.refused");
  const place = ({ slide, language, field }: RefusedText): string => {
    if (slide === null) return t(POSTS[field ?? ""] ?? "text");
    return t(language === "en" ? "slideEn" : "slidePt", { number: slide });
  };
  if (insured.refused.length === 0) return null;
  return (
    <ul aria-label={t("label")} className="flex flex-col gap-2 text-sm">
      {insured.refused.map((each) => (
        <li key={JSON.stringify(each)}>
          <span className="block text-text-muted">{place(each)}</span>
          <q className="break-words">{each.words}</q>
        </li>
      ))}
    </ul>
  );
}
