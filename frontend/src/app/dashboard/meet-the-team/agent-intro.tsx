"use client";

import { useTranslations } from "next-intl";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import {
  AgentFace,
  useStudioTeam,
  type StudioRole,
} from "@/modules/studio-team";

const NAME_HEIGHT = 20;
const NAME_WIDTH = 96;

/** What the person does at this point. */
export function YourTurn({
  children,
}: Readonly<{ children: React.ReactNode }>): React.ReactElement {
  const page = useTranslations("meetTheTeam");
  return (
    <p className="max-w-[58ch] text-[15px] leading-6 text-text-primary">
      <strong className="font-semibold text-neon-cyan">
        {page("yourTurn")}:
      </strong>{" "}
      {children}
    </p>
  );
}

interface AgentIntroProps {
  role: StudioRole;
  /** What the person does, where the studio has another text for it. */
  you?: "you" | "youFiles";
}

/** An agent with the name this studio gave them, telling what they do. */
export function AgentIntro({
  role,
  you = "you",
}: Readonly<AgentIntroProps>): React.ReactElement {
  const t = useTranslations("meetTheTeam.agents");
  const team = useStudioTeam();
  const name = team.data?.find((agent) => agent.role === role)?.name;
  return (
    <div className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-x-4 gap-y-3 sm:gap-x-5">
      <div className="self-start sm:row-span-2">
        <AgentFace
          role={role}
          name={name ?? t(`${role}.role`)}
          size="portrait"
        />
      </div>
      <div>
        {team.isPending ? (
          <div className="flex h-7 items-center">
            <NeonSkeleton height={NAME_HEIGHT} width={NAME_WIDTH} />
          </div>
        ) : null}
        <h3 className="break-words">
          {name ? (
            <>
              <span className="block text-xl font-bold leading-7 text-text-primary">
                {name}
              </span>{" "}
            </>
          ) : null}
          <span className="block text-sm font-normal text-text-muted">
            {t(`${role}.role`)}
          </span>
        </h3>
      </div>
      <div className="col-span-2 space-y-3 sm:col-span-1">
        <p className="max-w-[58ch] text-[15px] leading-6 text-text-primary">
          {t(`${role}.text`)}
        </p>
        <YourTurn>{t(`${role}.${you}`)}</YourTurn>
      </div>
    </div>
  );
}
