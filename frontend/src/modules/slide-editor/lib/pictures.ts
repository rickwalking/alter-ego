import type { SlidePictures } from "@/schemas/slide-editor";
import { PICTURES } from "../constants";
import { drawsItsOwn, hasPicturePlace, printsPicture } from "./live-look";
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

function bodyOnPage(view: EditorView): string {
  return view.drawing?.bodies[view.slides.indexOf(view.slide)] ?? "";
}

/** Whether the slide on the page has a place for a picture, and pictures are made. */
export function takesPictures(view: EditorView): boolean {
  return areReady(view.pictures) && hasPicturePlace(bodyOnPage(view));
}

/** Whether the slide on the page has no picture of its own to go back to. */
export function hasNoOwnPicture(view: EditorView): boolean {
  return drawsItsOwn(bodyOnPage(view));
}

/** Whether the slide on the page is left without any picture once the chosen one is off. */
export function hasNothingUnder(view: EditorView): boolean {
  return view.drawing?.withoutOwnPicture.includes(view.slide.index) ?? false;
}

/** Whether the slide on the page shows a generated picture or, if wanted, its drawing. */
export function canGoBackToDrawing(view: EditorView): boolean {
  return printsPicture(bodyOnPage(view));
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
