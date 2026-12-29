import type { SlideIssue, SlidePictures } from "@/schemas/slide-editor";
import type { EditorView, SlideEditing } from "../types";
import type { Holds } from "../types-holds";
import { issuesOf } from "./issues";
import { sameContent, slideAt } from "./slides";

const VOICE = "voice_score";

/** The first thing to fix on each slide; one that names no slide comes last. */
function findingsOf(editing: SlideEditing): SlideIssue[] {
  const places = [...editing.slides.map(({ index }) => index), null];
  return places.flatMap((slide) =>
    issuesOf(editing, slide)
      .filter((issue) => issue.blocking)
      .slice(0, 1),
  );
}

function isChanged({ server, slides }: SlideEditing): boolean {
  return (
    server.changed ||
    slides.some((slide) => {
      const stored = slideAt(server.slides, slide.index);
      return !stored || !sameContent(stored, slide);
    })
  );
}

/** What would refuse the pictures now, as far as the page knows. */
export function holdsOf(
  editing: SlideEditing,
  pictures: SlidePictures | null,
): Holds {
  const changed = isChanged(editing);
  return {
    findings: findingsOf(editing),
    voice: pictures?.reason === VOICE && !changed,
    changed,
  };
}

/** Show the slide of a finding, with the text it is about open when it names one. */
export function openFinding(
  view: EditorView,
  { slide_index: index, locale, field }: SlideIssue,
): void {
  if (index === null) {
    return;
  }
  if (index !== view.current) {
    view.show(index);
  }
  const texts = locale ? slideAt(view.slides, index)?.texts[locale] : undefined;
  if (locale && field && texts?.[field] !== undefined) {
    view.setLanguage(locale);
    view.select(field);
  }
}
