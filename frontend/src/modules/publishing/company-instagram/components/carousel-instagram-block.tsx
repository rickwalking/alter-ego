"use client";

import { useLocale, useTranslations } from "next-intl";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import { LoadProblem } from "@/components/molecules/load-problem";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import {
  ChannelBlock,
  ChannelLink,
  ChannelStatus,
} from "@/modules/publishing/distribution/components/review/channel-block";
import { formatScheduledAt } from "@/modules/publishing/distribution/lib/schedule-time";
import {
  isOnItsWay,
  useCompanyPublication,
} from "../hooks/use-company-publication";
import {
  NOT_CONNECTED,
  PERHAPS_PUBLISHED,
  problemKey,
  TOKEN_PROBLEMS,
} from "../refusals";
import type {
  CarouselInstagramProps,
  CompanyRefusalProps,
  PublicationActionsProps,
  PublicationProps,
} from "../types";
import { CompanyRefusal } from "./company-refusal";
import { InsurerApproval } from "./insurer-approval";
import { PublicationActions } from "./publication-actions";
import { RefusedTexts } from "./refused-texts";

/** Out, on its way, planned, or why the last attempt failed. */
function PublicationStatus({
  publication,
}: Readonly<PublicationProps>): React.ReactElement | null {
  const t = useTranslations("companyInstagram");
  const locale = useLocale();
  const { state, permalink, problem, due_at: due } = publication;
  if (state === "published") {
    return (
      <>
        <ChannelStatus tone="good">{t("carousel.published")}</ChannelStatus>
        {permalink && (
          <ChannelLink href={permalink}>{t("carousel.see")}</ChannelLink>
        )}
      </>
    );
  }
  if (isOnItsWay(publication)) {
    return (
      <ChannelStatus tone="plain">
        {t(problem ? "carousel.triesAgain" : "carousel.publishing")}
      </ChannelStatus>
    );
  }
  if (state === "waiting" && due) {
    const when = formatScheduledAt(due, locale);
    return (
      <ChannelStatus tone="good">
        {t("carousel.planned", { when })}
      </ChannelStatus>
    );
  }
  return state === "failed" && problem !== publication.refusal ? (
    <ChannelStatus tone="bad">
      {t("carousel.failed")} {t(`problems.${problemKey(problem ?? "")}`)}
    </ChannelStatus>
  ) : null;
}

/** What is in the way, and the page that solves it, if one does. */
function InTheWay({
  code,
  missing,
}: Readonly<CompanyRefusalProps>): React.ReactElement {
  const t = useTranslations("companyInstagram");
  const isConnection = code === NOT_CONNECTED || TOKEN_PROBLEMS.has(code);
  return (
    <>
      <CompanyRefusal code={code} missing={missing} />
      {isConnection && (
        <ChannelLink href={DASHBOARD_ROUTES.INSTAGRAM} external={false}>
          {t("carousel.connect")}
        </ChannelLink>
      )}
    </>
  );
}

/** What can be done with the carousel as it stands. */
function NextStep(
  props: Readonly<PublicationActionsProps>,
): React.ReactElement | null {
  const { publication, projectId, unsaved } = props;
  const { refusal, missing, insured, state, automatic } = publication;
  const isOver =
    publication.state === "published" ||
    publication.state === "publishing" ||
    publication.problem === PERHAPS_PUBLISHED;
  if (isOver) return null;
  return (
    <>
      {refusal ? (
        <InTheWay code={refusal} missing={missing} />
      ) : (
        <PublicationActions {...props} />
      )}
      {insured && <RefusedTexts insured={insured} />}
      {insured?.refused.length === 0 && (
        <InsurerApproval
          projectId={projectId}
          insured={insured}
          unsaved={unsaved}
          publishes={automatic && state === null}
        />
      )}
    </>
  );
}

/** One approved carousel on the company's own Instagram. */
export function CarouselInstagramBlock({
  projectId,
  unsaved,
  cover,
  caption,
}: Readonly<CarouselInstagramProps>): React.ReactElement {
  const t = useTranslations("companyInstagram");
  const { data, isPending, isFetching, refetch } =
    useCompanyPublication(projectId);
  const account = data?.state === "published" ? null : data?.account_name;
  return (
    <ChannelBlock
      title={t("carousel.title")}
      hint={account ? t("carousel.account", { name: account }) : undefined}
    >
      {isPending && (
        <NeonSpinner size="sm" aria-label={t("carousel.loading")} />
      )}
      {data && (
        <>
          <PublicationStatus publication={data} />
          <NextStep
            projectId={projectId}
            publication={data}
            unsaved={unsaved}
            cover={cover}
            caption={caption}
          />
        </>
      )}
      {!data && !isPending && (
        <LoadProblem
          what="companyPublication"
          retrying={isFetching}
          onRetry={() => void refetch()}
        />
      )}
    </ChannelBlock>
  );
}
