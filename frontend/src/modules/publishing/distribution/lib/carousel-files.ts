import { API_ENDPOINTS } from "@/constants/api";
import {
  appendCacheBuster,
  slideUrlsForPublishPanel,
} from "@/lib/carousel-media-url";
import type { StageSlide } from "@/modules/publishing/distribution/components/review/types";
import type {
  ViewerLanguage,
  ViewerSlideSource,
} from "@/modules/publishing/distribution/types";
import { viewerSlidePaths, viewerSlideTitle } from "./viewer-slides";

/** Where the finished files of a carousel are. */
export interface CarouselFiles {
  title: string;
  slides: readonly StageSlide[];
  pdfHrefs: Readonly<Record<ViewerLanguage, string>>;
}

export interface CarouselFilesSource extends ViewerSlideSource {
  /** The version just made on this page, if any. */
  version: string | null;
}

const FILE_NUMBER = /slide_(\d+)/;

/** The addresses change with every version, so no old file is shown. */
export function carouselFiles(source: CarouselFilesSource): CarouselFiles {
  const { project, language, version } = source;
  const updatedAt = [project.updated_at, version].filter(Boolean).join("-");
  const paths = viewerSlidePaths(source);
  const urls = slideUrlsForPublishPanel({
    projectId: project.id,
    paths,
    language,
    updatedAt,
    versions: project.picture_versions,
  });
  const pdf = (lang: ViewerLanguage): string =>
    appendCacheBuster(
      `${API_ENDPOINTS.CAROUSEL_PDF(project.id)}?lang=${lang}`,
      updatedAt,
    );
  return {
    title: viewerSlideTitle(project, language),
    slides: urls.map((url, index) => ({
      url,
      number: Number(FILE_NUMBER.exec(paths[index] ?? "")?.[1] ?? index + 1),
    })),
    pdfHrefs: { pt: pdf("pt"), en: pdf("en") },
  };
}
