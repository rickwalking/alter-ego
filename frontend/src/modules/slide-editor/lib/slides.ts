import type { SlideEditorState, SlideWork } from "@/schemas/slide-editor";
import { ADDED_LIST, LANGUAGE_PT, STAGE } from "../constants";
import type { LookChange, SlideEditing, TextPlace } from "../types";
import type { Rearranged } from "../types";
import { sameLook } from "./look";
import { withMovedWords } from "./moved-words";
import { withMove } from "./moves";
import { samePoints, withPoints } from "./points";

type ByLanguage<Value> = Record<string, Record<string, Value>>;

function sameValues<Value>(
  one: Record<string, Value>,
  other: Record<string, Value>,
): boolean {
  const keys = new Set([...Object.keys(one), ...Object.keys(other)]);
  return [...keys].every((key) => one[key] === other[key]);
}

function sameByLanguage<Value>(
  one: ByLanguage<Value>,
  other: ByLanguage<Value>,
): boolean {
  const languages = new Set([...Object.keys(one), ...Object.keys(other)]);
  return [...languages].every((each) =>
    sameValues(one[each] ?? {}, other[each] ?? {}),
  );
}

/** A name for one text of one slide. */
export function placeKey({ slide, language, path }: TextPlace): string {
  return [slide, language, path].join(" ");
}

/** The texts as the API stores them: without the spaces around them. */
function trimmed(texts: ByLanguage<string>): ByLanguage<string> {
  return mapTexts(texts, (text) => text.trim());
}

function mapTexts(
  texts: ByLanguage<string>,
  change: (text: string, language: string, path: string) => string,
): ByLanguage<string> {
  return Object.fromEntries(
    Object.entries(texts).map(([language, own]) => [
      language,
      Object.fromEntries(
        Object.entries(own).map(([path, text]) => [
          path,
          change(text, language, path),
        ]),
      ),
    ]),
  );
}

/** Whether both slides would be drawn alike, approved or not. */
export function sameContent(one: SlideWork, other: SlideWork): boolean {
  return (
    sameByLanguage(trimmed(one.texts), trimmed(other.texts)) &&
    sameByLanguage(one.sizes, other.sizes) &&
    sameLook(one.look, other.look) &&
    samePoints(one, other)
  );
}

function sameSlide(one: SlideWork, other: SlideWork): boolean {
  return one.approved === other.approved && sameContent(one, other);
}

export function slideAt<Slide extends SlideWork>(
  slides: Slide[],
  index: number,
): Slide | undefined {
  return slides.find((slide) => slide.index === index);
}

/** Only the work of each slide, without what the API adds to it. */
export function workOf(slides: SlideWork[]): SlideWork[] {
  return slides.map(({ index, texts, sizes, approved, look, lists }) => ({
    index,
    texts,
    sizes,
    approved,
    look,
    lists,
  }));
}

/** The slides of `after` that `before` does not have like that. */
export function changedSlides(
  before: SlideWork[],
  after: SlideWork[],
): SlideWork[] {
  return after.filter((slide) => {
    const known = slideAt(before, slide.index);
    return !known || !sameSlide(known, slide);
  });
}

function withSlide(
  slides: SlideWork[],
  index: number,
  change: (slide: SlideWork) => SlideWork,
): SlideWork[] {
  return slides.map((slide) => (slide.index === index ? change(slide) : slide));
}

/** An approval was given to a slide as it was: changed, it is a draft again. */
function withContent(
  slides: SlideWork[],
  index: number,
  change: (slide: SlideWork) => SlideWork,
): SlideWork[] {
  return withSlide(slides, index, (before) => {
    const after = change(before);
    return sameContent(before, after) ? after : { ...after, approved: false };
  });
}

/** A text changed; the words styled in it keep their style. */
export function withText(
  slides: SlideWork[],
  { slide, language, path }: TextPlace,
  text: string,
): SlideWork[] {
  return withContent(slides, slide, (each) => ({
    ...each,
    texts: {
      ...each.texts,
      [language]: { ...each.texts[language], [path]: text },
    },
    look: withMovedWords(each.look, { language, path }, [
      each.texts[language]?.[path] ?? "",
      text,
    ]),
  }));
}

/** The slides whose published texts were changed, though they have to stay. */
export function withoutPublished(
  { slides: stored }: SlideEditorState,
  slides: SlideWork[],
): number[] {
  return slides
    .filter((slide) =>
      Object.entries(slideAt(stored, slide.index)?.published ?? {}).some(
        ([path, text]) =>
          text.trim() !== (slide.texts[LANGUAGE_PT]?.[path] ?? "").trim(),
      ),
    )
    .map((slide) => slide.index);
}

/** Every published text as it was; everything else stays changed. */
export function withPublished(
  { slides: stored }: SlideEditorState,
  changed: SlideWork[],
): SlideWork[] {
  const slides = changed.map((slide) => {
    const own = slideAt(stored, slide.index);
    const isKept = !own || samePoints(own, slide);
    return isKept ? slide : (workOf([own])[0] ?? slide);
  });
  return stored.reduce(
    (all, { index, published }) =>
      Object.entries(published).reduce(
        (each, [path, text]) =>
          withText(each, { slide: index, language: LANGUAGE_PT, path }, text),
        all,
      ),
    slides,
  );
}

/** A text at its own size has no step. */
export function withStep(
  slides: SlideWork[],
  { slide, language, path }: TextPlace,
  step: number,
): SlideWork[] {
  return withContent(slides, slide, (each) => {
    const others = Object.entries(each.sizes[language] ?? {}).filter(
      ([other]) => other !== path,
    );
    const steps = Object.fromEntries(
      step === 0 ? others : [...others, [path, step]],
    );
    return { ...each, sizes: { ...each.sizes, [language]: steps } };
  });
}

export function withLook(
  slides: SlideWork[],
  index: number,
  change: LookChange,
): SlideWork[] {
  return withContent(slides, index, (each) => ({
    ...each,
    look: change(each.look),
  }));
}

/** Other points in a list of a slide; one it does not have is no list of its. */
export function withArranged(
  slides: SlideWork[],
  { slide, list, points, move }: Rearranged,
): SlideWork[] {
  const part = `${list}[${points.length - 1}]`;
  return withContent(slides, slide, (each) => {
    if (list !== ADDED_LIST && !(list in each.lists)) {
      return each;
    }
    const arranged = withPoints(each, list, points);
    return move
      ? { ...arranged, look: withMove(arranged.look, part, move) }
      : arranged;
  });
}

export function withApproval(
  slides: SlideWork[],
  index: number,
  approved: boolean,
): SlideWork[] {
  return withSlide(slides, index, (each) => ({ ...each, approved }));
}

/** Whether a slide has to be reopened before it changes; a finished carousel needs none. */
export function isClosed(
  { server }: Pick<SlideEditing, "server">,
  slide: SlideWork,
): boolean {
  return server.stage !== STAGE.FINISHED && slide.approved;
}

/** The slide to approve after `index`: the next one that waits, or the first. */
export function nextToApprove(
  slides: SlideWork[],
  index: number,
): number | null {
  const waiting = slides.filter(
    (slide) => !slide.approved && slide.index !== index,
  );
  const next = waiting.find((slide) => slide.index > index) ?? waiting[0];
  return next?.index ?? null;
}

/** Saving a finished carousel approves what was changed in it. */
export function withAllApproved(slides: SlideWork[]): SlideWork[] {
  return slides.map((slide) => ({ ...slide, approved: true }));
}

/** The slides approved now that were not in `saved`. */
export function newlyApproved(
  saved: SlideWork[],
  slides: SlideWork[],
): SlideWork[] {
  return slides.filter(
    (slide) => slide.approved && !slideAt(saved, slide.index)?.approved,
  );
}

/**
 * What to send next. An approved slide takes no change, so one that was reopened,
 * changed and approved again between two saves is sent open first.
 */
export function nextSave(saved: SlideWork[], slides: SlideWork[]): SlideWork[] {
  const changed = changedSlides(saved, slides);
  const reopened = changed.filter((slide) => {
    const before = slideAt(saved, slide.index);
    return before?.approved && slide.approved && !sameContent(before, slide);
  });
  return reopened.length > 0
    ? reopened.map((slide) => ({ ...slide, approved: false }))
    : changed;
}

/** The texts the API wrote itself, where the page still has the ones it sent. */
function withCorrected(
  slide: SlideWork,
  before: SlideWork,
  after: SlideWork,
): SlideWork {
  if (!samePoints(slide, before) || !samePoints(slide, after)) {
    return slide;
  }
  const texts = mapTexts(slide.texts, (text, language, path) => {
    const stored = after.texts[language]?.[path] ?? text;
    const isAsSent = text === before.texts[language]?.[path];
    return isAsSent && stored !== text.trim() ? stored : text;
  });
  return sameByLanguage(texts, slide.texts) ? slide : { ...slide, texts };
}

/**
 * The slides as the API stored them, where nothing was changed meanwhile. Spaces at
 * the end stay, since the next word may be on its way.
 */
export function adopted(
  slides: SlideWork[],
  sent: SlideWork[],
  stored: SlideEditorState,
): SlideWork[] {
  return slides.map((slide) => {
    const before = slideAt(sent, slide.index);
    const after = slideAt(stored.slides, slide.index);
    if (!before || !after) {
      return slide;
    }
    if (!sameSlide(slide, before)) {
      return withCorrected(slide, before, after);
    }
    return sameSlide(slide, after) ? slide : (workOf([after])[0] ?? slide);
  });
}

/** An older version of the slides; a slide it changes has to be approved again. */
export function putBack(
  slides: SlideWork[],
  version: SlideWork[],
): SlideWork[] {
  return slides.map((slide) => {
    const older = slideAt(version, slide.index);
    return !older || sameContent(slide, older)
      ? slide
      : { ...older, approved: false };
  });
}

/** The look of `from` on other texts: its styled words are looked for in them. */
function lookOn(from: SlideWork, texts: SlideWork["texts"]): SlideWork["look"] {
  const places = Object.entries(from.look.words).flatMap(([language, own]) =>
    Object.keys(own).map((path) => ({ language, path })),
  );
  return places.reduce((look, place) => {
    const { language, path } = place;
    const [before, after] = [from.texts, texts].map(
      (each) => each[language]?.[path] ?? "",
    );
    return withMovedWords(look, place, [before ?? "", after ?? ""]);
  }, from.look);
}

/**
 * The newer slides with the changes made here on top. A slide changed here is open
 * again; one changed only by the other person is theirs. Where points came, went or
 * moved, texts of the two cannot be told apart, and the slide is the one made here.
 */
export function onTopOf(
  newer: SlideWork[],
  base: SlideWork[],
  mine: SlideWork[],
): SlideWork[] {
  return newer.map((theirs) => {
    const before = slideAt(base, theirs.index);
    const own = slideAt(mine, theirs.index);
    if (!before || !own || sameContent(before, own)) {
      return theirs;
    }
    if (!samePoints(before, own) || !samePoints(before, theirs)) {
      return { ...own, approved: false };
    }
    const typed = (text: string, language: string, path: string): string => {
      const now = own.texts[language]?.[path];
      return now === undefined || now === before.texts[language]?.[path]
        ? text
        : now;
    };
    const texts = mapTexts(theirs.texts, typed);
    const styled = sameLook(before.look, own.look) ? theirs : own;
    return {
      ...theirs,
      texts,
      sizes: sameByLanguage(before.sizes, own.sizes) ? theirs.sizes : own.sizes,
      look: lookOn(styled, texts),
      approved: false,
    };
  });
}
