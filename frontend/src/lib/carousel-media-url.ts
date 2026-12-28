import { API_ENDPOINTS } from "@/constants/api";
import {
  PICTURE_QUERY,
  PICTURE_WIDTHS,
  type PictureWidth,
} from "@/constants/pictures";

const SLIDE_FILENAME_PATTERN = /slide_\d+(?:\.jpg)?/;
const PREVIEW_IMAGES_SEGMENT = "/preview/images/";
const PUBLIC_IMAGES_SEGMENT = "/images/";
const OWN_PICTURES_PREFIX = "/api/";
const LANG_QUERY_PATTERN = /[?&]lang=(pt|en)(?:&|$)/;

function withQuery(path: string, query: URLSearchParams): string {
  return query.size > 0 ? `${path}?${query}` : path;
}

/** The language and the version of a public picture, and nothing else. */
function publicQuery(query: string): URLSearchParams {
  const asked = new URLSearchParams(query);
  const kept = new URLSearchParams();
  for (const name of [PICTURE_QUERY.LANGUAGE, PICTURE_QUERY.VERSION]) {
    const value = asked.get(name);
    if (value) kept.set(name, value);
  }
  return kept;
}

/** The small copy of a picture of this site; a picture from elsewhere stays as it is. */
export function smallPicture(url: string, width: PictureWidth): string {
  if (!url.startsWith(OWN_PICTURES_PREFIX)) {
    return url;
  }
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}${PICTURE_QUERY.WIDTH}=${width}`;
}

/** A photo of the library, small. */
export function libraryThumbnail(assetId: string): string {
  return smallPicture(
    API_ENDPOINTS.CREATOR_ASSET_IMAGE(assetId),
    PICTURE_WIDTHS.THUMB,
  );
}

/**
 * Map owner-only preview URLs to the public carousel image route.
 *
 * The public `/images/{file}` route resolves the shared raw
 * image first, then the rendered slide of `?lang=` (same order as the preview
 * route), so the language is kept instead of being dropped. A public address also
 * keeps its version; that of a preview names another file and is dropped.
 */
export function toPublicCarouselImageUrl(url: string): string {
  const [pathOnly = "", query = ""] = url.split("?");
  if (!pathOnly.includes(PREVIEW_IMAGES_SEGMENT)) {
    return withQuery(pathOnly, publicQuery(query));
  }
  const publicPath = pathOnly.replace(
    PREVIEW_IMAGES_SEGMENT,
    PUBLIC_IMAGES_SEGMENT,
  );
  const lang = LANG_QUERY_PATTERN.exec(`?${query}`)?.[1];
  return lang ? `${publicPath}?lang=${lang}` : publicPath;
}

/** Append a cache-buster without breaking existing query strings. */
export function appendCacheBuster(url: string, version: string): string {
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}v=${encodeURIComponent(version)}`;
}

function slideFilenameFromPath(path: string): string | null {
  const match = SLIDE_FILENAME_PATTERN.exec(path);
  if (!match) {
    return null;
  }
  return match[0].endsWith(".jpg") ? match[0] : `${match[0]}.jpg`;
}

/** Map public slide paths to owner-scoped preview routes for draft carousels. */
export function toAuthenticatedPreviewSlideUrl(
  path: string,
  projectId: string,
  language: "pt" | "en",
): string {
  const filename = slideFilenameFromPath(path);
  if (!filename) {
    return path;
  }
  return `${API_ENDPOINTS.CAROUSEL_PREVIEW_IMAGE(projectId, filename)}?lang=${language}`;
}

export interface SlideUrlsForPublishPanelOptions {
  projectId: string;
  paths: string[];
  language: "pt" | "en";
  updatedAt: string;
  /** The version of each picture, by language and file name. */
  versions?: Readonly<Record<string, Readonly<Record<string, string>>>>;
}

/**
 * The slides at their present version, so the browser keeps them. One whose version is
 * not known gets the time of the carousel, which the browser has to ask about again.
 */
export function slideUrlsForPublishPanel({
  projectId,
  paths,
  language,
  updatedAt,
  versions,
}: SlideUrlsForPublishPanelOptions): string[] {
  return paths.map((path) =>
    appendCacheBuster(
      toAuthenticatedPreviewSlideUrl(path, projectId, language),
      versions?.[language]?.[slideFilenameFromPath(path) ?? ""] ?? updatedAt,
    ),
  );
}
