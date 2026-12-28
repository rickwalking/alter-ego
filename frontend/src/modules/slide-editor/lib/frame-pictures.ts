import { PICTURE_PLACES } from "./live-look";

const COMING = "data-coming";
const FAILED = "data-failed";
const PLACE_COLOR = "rgb(128 144 160 / 0.35)";

/**
 * A picture that is on its way pulses where it will be, after a moment, so that one the
 * browser still has does not flash each time the slide is drawn.
 */
export const PICTURE_STYLE = `
@keyframes picture-coming { from { background-color: ${PLACE_COLOR}; } to { background-color: transparent; } }
:has(> img[${COMING}]) { animation: picture-coming 1s ease-in-out 200ms infinite alternate; }
:has(> img[${FAILED}]) { background-color: ${PLACE_COLOR}; }
img[${FAILED}] { visibility: hidden; }
@media (prefers-reduced-motion: reduce) { :has(> img[${COMING}]) { animation: none; background-color: ${PLACE_COLOR}; } }`;

/** Mark the pictures of a drawn slide until they are there; `onFailed` for one that is not. */
export function watchPictures(
  page: Document,
  onFailed: () => void,
): () => void {
  const coming = [
    ...page.querySelectorAll<HTMLImageElement>(PICTURE_PLACES),
  ].filter((picture) => !picture.complete);
  const stops = coming.map((picture) => {
    const arrived = (): void => picture.removeAttribute(COMING);
    const failed = (): void => {
      arrived();
      picture.setAttribute(FAILED, "");
      onFailed();
    };
    picture.setAttribute(COMING, "");
    picture.addEventListener("load", arrived);
    picture.addEventListener("error", failed);
    return () => {
      picture.removeEventListener("load", arrived);
      picture.removeEventListener("error", failed);
    };
  });
  return () => stops.forEach((stop) => stop());
}
