import type { CoverPhotoSource } from "@/modules/slide-editor";
import type { CarouselCreateRequest } from "@/schemas/carousel";
import type { KeptPicture } from "@/schemas/slide-picture";

/** The cover the design makes, as it always did. */
export const DESIGN_COVER = "design";

export type CoverSource = CoverPhotoSource | typeof DESIGN_COVER;

/** Where a cover can come from. */
export const COVER_SOURCES: readonly CoverSource[] = [
  DESIGN_COVER,
  "person",
  "library",
];

export interface CompanyCover {
  source: CoverSource;
  /** The photo chosen for each source; it stays when another one is looked at. */
  photos: Partial<Record<CoverPhotoSource, KeptPicture>>;
}

export const USUAL_COVER: CompanyCover = { source: DESIGN_COVER, photos: {} };

/** The photo the cover gets; null for the design's own or before one is chosen. */
export function coverPhoto({
  source,
  photos,
}: CompanyCover): KeptPicture | null {
  return source === DESIGN_COVER ? null : (photos[source] ?? null);
}

/** Whether nothing is left to choose. */
export function isCoverReady(cover: CompanyCover): boolean {
  return cover.source === DESIGN_COVER || coverPhoto(cover) !== null;
}

/** What the create request says about the cover; nothing for the design's own. */
export function coverRequest(
  cover: CompanyCover,
): Pick<CarouselCreateRequest, "cover"> {
  const photo = coverPhoto(cover);
  return photo === null ? {} : { cover: photo.picture };
}
