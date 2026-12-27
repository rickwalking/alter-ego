import type { SlidePictures } from "@/schemas/slide-editor";
import { PICTURES } from "../constants";
import { hasPicturePlace } from "./live-look";
import type { EditorView, PicturePlace, SlidesStep } from "../types";

/** Whether the pictures are on the way and nobody has to do anything. */
export function areComing(pictures: SlidePictures | null): boolean {
  return (
    pictures?.state === PICTURES.STARTING || pictures?.state === PICTURES.MAKING
  );
}

/** Whether the pictures wait for a person. */
export function areWaiting(pictures: SlidePictures | null): boolean {
  return (
    pictures?.state === PICTURES.ASKED || pictures?.state === PICTURES.HELD
  );
}

/** Whether the slides have all they need to be finished. */
export function areReady(pictures: SlidePictures | null): boolean {
  return pictures === null || pictures.state === PICTURES.READY;
}

/** Whether the slide on the page has a place for a picture, and pictures are made. */
export function takesPictures(view: EditorView): boolean {
  const body = view.drawing?.bodies[view.slides.indexOf(view.slide)] ?? "";
  return areReady(view.pictures) && hasPicturePlace(body);
}

/** What the page says in the place of the picture of `slide`; null when it is there. */
export function pictureOf(
  { drawing, pictures, beingDrawn }: EditorView,
  slide: number,
): PicturePlace | null {
  if (!drawing?.withoutPicture.includes(slide)) {
    return null;
  }
  if (areComing(pictures)) {
    return beingDrawn.includes(slide) ? "drawing" : "queued";
  }
  return areWaiting(pictures) ? "later" : "missing";
}

export const NONE_DRAWN: SlidesStep["drawing"] = [];
