"use client";

import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { useLinkedInReturn } from "@/modules/publishing/distribution/hooks/use-linkedin-return";
import { pageLeftForLinkedIn } from "@/modules/publishing/distribution/lib/linkedin-return";
import { ChannelStatus } from "./channel-block";
import type { LinkedInReturnProps } from "./types";

/** Says how the connection went, and leads back to the carousel. */
export function LinkedInReturn({
  code,
  state,
}: Readonly<LinkedInReturnProps>): React.ReactElement {
  const t = useTranslations("reviewPage");
  const router = useRouter();
  const { name, problem } = useLinkedInReturn(code, state);
  const declined = code === null || state === null;
  const over = declined || name !== null || problem !== null;
  return (
    <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-5 px-6">
      <h1 className="text-2xl font-semibold">{t("linkedinReturn.title")}</h1>
      {over ? null : (
        <ChannelStatus tone="plain">
          {t("linkedinReturn.working")}
        </ChannelStatus>
      )}
      {name === null ? null : (
        <ChannelStatus tone="good">
          {t("linkedinReturn.done", { name })}
        </ChannelStatus>
      )}
      {declined ? (
        <ChannelStatus tone="bad">{t("linkedinReturn.declined")}</ChannelStatus>
      ) : null}
      {problem ? (
        <ChannelStatus tone="bad">
          {t(`linkedin.problems.${problem}`)}
        </ChannelStatus>
      ) : null}
      {over ? (
        <div>
          <NeonButton onClick={() => router.push(pageLeftForLinkedIn())}>
            {t("linkedinReturn.back")}
          </NeonButton>
        </div>
      ) : null}
    </main>
  );
}
