"use client";

import { useTranslations } from "next-intl";
import { NeonSearchBar } from "@/components/molecules/neon-search-bar";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import {
  BLOG_POSTS_I18N_NAMESPACE,
  mapBlogPostToDashboard,
} from "@/modules/editorial-operations";
import { useBlogPosts } from "@/modules/publishing";
import { RefreshArea } from "@/components/molecules/neon-loading";
import { NEON_RED } from "@/constants/neon";
import { BlogPostsFilters } from "@/app/dashboard/blog-posts/blog-posts-filters";
import { BlogPostsList } from "@/app/dashboard/blog-posts/blog-posts-grid";
import { BlogPostsSkeleton } from "@/app/dashboard/blog-posts/blog-posts-skeleton";
import { DeleteConfirmModal } from "@/app/dashboard/blog-posts/blog-posts-actions";
import { GenerateBlogPostAction } from "@/app/dashboard/blog-posts/generate-blog-post-modal";
import { NewBlogPostAction } from "@/app/dashboard/blog-posts/new-blog-post-modal";
import { useBlogPostActions } from "@/app/dashboard/blog-posts/use-blog-post-actions";
import { BlogPostsPager } from "@/app/dashboard/blog-posts/blog-posts-pager";
import {
  blogPostsPageCount,
  blogPostsPageFilters,
} from "@/app/dashboard/blog-posts/blog-posts-paging";
import {
  INITIAL_BLOG_POST_LIST_QUERY,
  useBlogPostsPaging,
} from "@/app/dashboard/blog-posts/use-blog-posts-paging";

interface BlogPostsStatusProps {
  loadError: string | null;
  notice: string | null;
}

/** The load error and the notice of an action that failed. */
function BlogPostsStatus({
  loadError,
  notice,
}: Readonly<BlogPostsStatusProps>): React.ReactElement {
  return (
    <>
      {loadError ? (
        <p
          className="text-center py-8"
          style={{ color: NEON_RED }}
          role="alert"
        >
          {loadError}
        </p>
      ) : null}
      {notice ? (
        <p
          className="text-center py-2"
          style={{ color: NEON_RED }}
          role="alert"
        >
          {notice}
        </p>
      ) : null}
    </>
  );
}

/**
 * Lists one API page at a time; status and search filter on the server. The
 * status filter and the old posts stay on screen while a new page loads.
 */
export default function BlogPostsPage(): React.ReactElement {
  const t = useTranslations(BLOG_POSTS_I18N_NAMESPACE);
  const {
    posts,
    total,
    loading,
    refreshing,
    error,
    setFilters,
    create,
    delete: deletePost,
    unpublish,
  } = useBlogPosts(blogPostsPageFilters(INITIAL_BLOG_POST_LIST_QUERY));
  const paging = useBlogPostsPaging(setFilters);
  const { deleteTarget, deleting, confirmDelete, cancelDelete, ...cards } =
    useBlogPostActions({ deletePost, unpublish });

  const dashboardPosts = posts.map(mapBlogPostToDashboard);
  const isFiltered = paging.statusFilter !== "" || paging.searchInput !== "";
  const hasList = !loading && (!error || posts.length > 0);

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: "Inter, system-ui, sans-serif" }}
    >
      <NeonTopBar
        title={t("title")}
        breadcrumb={[{ label: t("breadcrumbAll") }]}
        actions={
          <>
            <NeonSearchBar
              placeholder={t("searchPlaceholder")}
              value={paging.searchInput}
              onChange={paging.changeSearch}
              className="w-full sm:w-[200px]"
            />
            <NewBlogPostAction create={create} />
            <GenerateBlogPostAction />
          </>
        }
      />

      <div className="p-7 flex flex-col gap-4">
        {(loading || hasList) && (
          <BlogPostsFilters
            statusFilter={paging.statusFilter}
            onStatusFilterChange={paging.changeStatus}
            shownCount={dashboardPosts.length}
            loading={loading}
            totalCount={Math.max(total, dashboardPosts.length)}
          />
        )}
        <BlogPostsStatus
          loadError={error ? t("errors.loadFailed") : null}
          notice={cards.actionError}
        />
        {loading && <BlogPostsSkeleton />}
        {hasList && (
          <RefreshArea refreshing={refreshing} className="flex flex-col gap-4">
            <BlogPostsList
              posts={dashboardPosts}
              hasNoPosts={!isFiltered && total === 0}
              actions={cards.actions}
            />
            <BlogPostsPager
              page={paging.page}
              pageCount={blogPostsPageCount(total)}
              onPageChange={paging.goToPage}
            />
          </RefreshArea>
        )}
      </div>
      <DeleteConfirmModal
        post={deleteTarget}
        deleting={deleting}
        onConfirm={() => void confirmDelete()}
        onCancel={cancelDelete}
      />
    </div>
  );
}
