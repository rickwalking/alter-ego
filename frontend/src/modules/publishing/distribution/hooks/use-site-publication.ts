"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { API_ENDPOINTS, HTTP_METHODS } from "@/constants/api";
import { PUBLIC_ROUTE_PATHS } from "@/constants/public-routes";
import { apiCallNoContent } from "@/lib/api-client";
import { useCarouselPublicPostHref } from "@/modules/publishing/blog/hooks/use-carousel-public-post-href";
import type { SitePublication } from "./types";

/**
 * Put the carousel on the public site, or take it off. Its page is the blog post
 * made from it, else the carousel's own page.
 */
export function useSitePublication(
  projectId: string,
  onChanged: () => Promise<unknown>,
): SitePublication {
  const post = useCarouselPublicPostHref(projectId);
  const [failed, setFailed] = useState(false);
  const afterwards = (): Promise<unknown> =>
    Promise.all([onChanged(), post.refetch()]);
  const { mutateAsync: publish, isPending } = useMutation({
    mutationFn: () =>
      apiCallNoContent(API_ENDPOINTS.CAROUSEL_PUBLISH(projectId), {
        method: HTTP_METHODS.POST,
      }),
    onSuccess: afterwards,
  });
  const { mutateAsync: takeOff } = useMutation({
    mutationFn: () =>
      apiCallNoContent(API_ENDPOINTS.CAROUSEL_UNPUBLISH(projectId), {
        method: HTTP_METHODS.POST,
      }),
    onSuccess: afterwards,
  });
  return {
    href: post.href ?? PUBLIC_ROUTE_PATHS.CAROUSEL_VIEWER(projectId),
    pending: isPending,
    failed,
    publish: async () => {
      setFailed(false);
      try {
        await publish();
      } catch {
        setFailed(true);
      }
    },
    takeOff,
  };
}
