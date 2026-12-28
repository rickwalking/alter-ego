"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import { usePersonalDeployment } from "@/components/providers";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import { useCreateBlogFromCarousel } from "@/modules/publishing/blog/generation/use-create-blog-from-carousel";
import { useSitePublication } from "@/modules/publishing/distribution/hooks/use-site-publication";
import {
  ChannelBlock,
  ChannelLink,
  ChannelStatus,
  TextButton,
} from "./channel-block";
import type {
  BlogActionProps,
  SiteBlockProps,
  TakeOffSiteProps,
} from "./types";

/** Takes the carousel off the site, after saying what stays. */
function TakeOffSite({
  onConfirm,
}: Readonly<TakeOffSiteProps>): React.ReactElement {
  const t = useTranslations("reviewPage.site");
  const hasBlog = usePersonalDeployment();
  const [asking, setAsking] = useState(false);
  return (
    <>
      <TextButton onClick={() => setAsking(true)}>{t("takeOff")}</TextButton>
      {asking ? (
        <NeonConfirmDialog
          title={t("confirm.title")}
          body={
            <div className="space-y-2">
              <p>{t("confirm.body")}</p>
              <p>{t(hasBlog ? "confirm.staysWithBlog" : "confirm.stays")}</p>
              <p>{t("confirm.pictures")}</p>
            </div>
          }
          confirmLabel={t("takeOff")}
          cancelLabel={t("confirm.cancel")}
          errorFallback={t("confirm.failed")}
          onConfirm={async () => {
            await onConfirm();
            setAsking(false);
          }}
          onClose={() => setAsking(false)}
        />
      ) : null}
    </>
  );
}

/** Has a post written from the carousel, as a draft, or leads to the one there is. */
function BlogAction({
  projectId,
  isPublic,
  unsaved,
}: Readonly<BlogActionProps>): React.ReactElement {
  const t = useTranslations("reviewPage.site");
  const { pending, failed, existingPostId, create } =
    useCreateBlogFromCarousel(projectId);
  return (
    <div className="space-y-1.5">
      <NeonButton
        variant="outline"
        disabled={unsaved}
        loading={pending}
        onClick={() => void create()}
      >
        {t(pending ? "blog.creating" : "blog.create")}
      </NeonButton>
      {isPublic ? null : (
        <p className="text-sm text-text-muted">{t("blog.private")}</p>
      )}
      {existingPostId ? (
        <p role="status" className="text-sm">
          {t("blog.exists")}{" "}
          <ChannelLink
            href={DASHBOARD_ROUTES.BLOG_POST_EDIT(existingPostId)}
            external={false}
          >
            {t("blog.open")}
          </ChannelLink>
        </p>
      ) : null}
      {failed ? (
        <ChannelStatus tone="bad">{t("blog.failed")}</ChannelStatus>
      ) : null}
    </div>
  );
}

/** The carousel on the public site, and the blog post made from it. */
export function SiteBlock({
  projectId,
  isPublic,
  mayPublish,
  unsaved,
  onChanged,
}: Readonly<SiteBlockProps>): React.ReactElement {
  const t = useTranslations("reviewPage.site");
  const hasBlog = usePersonalDeployment();
  const site = useSitePublication(projectId, onChanged);
  return (
    <ChannelBlock title={t(hasBlog ? "titleWithBlog" : "title")}>
      {isPublic ? (
        <>
          <ChannelStatus tone="good">{t("online")}</ChannelStatus>
          <div className="flex flex-wrap gap-4">
            <ChannelLink href={site.href}>{t("see")}</ChannelLink>
            <TakeOffSite onConfirm={site.takeOff} />
          </div>
        </>
      ) : null}
      {!isPublic && mayPublish ? (
        <NeonButton
          variant="outline"
          disabled={unsaved}
          loading={site.pending}
          onClick={() => void site.publish()}
        >
          {t("publish")}
        </NeonButton>
      ) : null}
      {site.failed ? (
        <ChannelStatus tone="bad">{t("failed")}</ChannelStatus>
      ) : null}
      {hasBlog ? (
        <BlogAction
          projectId={projectId}
          isPublic={isPublic}
          unsaved={unsaved}
        />
      ) : null}
    </ChannelBlock>
  );
}
