import { useCallback, useState } from "react";
import { HTTP_STATUS } from "@/constants/api";
import { ApiError } from "@/lib/api-client";
import type { SlideWork } from "@/schemas/slide-editor";
import { ASK_PROBLEMS, ASK_REFUSALS } from "../constants";
import { toTyped } from "../lib/inline-text";
import { isBusy, isDraftChanged, refusalCode } from "../lib/refusal";
import { storedWords, type StoredWords } from "../lib/selection";
import { slideAt } from "../lib/slides";
import type { TextPart, TextPlace } from "../types";
import type { Answer, AskInput, Asking, RewordInput } from "./types";
import { rewordSlide } from "./use-slide-queries";

function problemOf(error: unknown): string {
  const code = refusalCode(error);
  if (code !== null && ASK_REFUSALS.has(code)) {
    return code;
  }
  const isTooOften =
    error instanceof ApiError && error.status === HTTP_STATUS.TOO_MANY_REQUESTS;
  return isTooOften ? ASK_PROBLEMS.TOO_OFTEN : ASK_PROBLEMS.FAILED;
}

function textIn(
  slides: SlideWork[],
  { slide, language, path }: TextPlace,
): string {
  return slideAt(slides, slide)?.texts[language]?.[path] ?? "";
}

/** The chosen words in the text as it was saved; null when saving moved them. */
function savedWords(text: string, part: TextPart | null): StoredWords | null {
  if (part === null) {
    return storedWords(text, null);
  }
  const { start, end } = part;
  const same = toTyped(text).slice(start, end) === part.text.slice(start, end);
  return same ? storedWords(text, part) : null;
}

/** Says why there is no suggestion, where the page has no notice for it. */
function useExplain({ view }: AskInput): (error: unknown) => string | null {
  const { meetConflict, meetBusy } = view.editing;
  return useCallback(
    (error) => {
      if (isDraftChanged(error)) {
        meetConflict();
        return null;
      }
      if (isBusy(error)) {
        meetBusy();
        return null;
      }
      return problemOf(error);
    },
    [meetConflict, meetBusy],
  );
}

/** What the writer answers about the text as it is saved; null when it is not. */
async function answerOf(
  { view, place }: AskInput,
  wanted: Pick<RewordInput, "wish" | "feedback">,
): Promise<Answer | null> {
  const { slide, language, path } = place;
  const seen = await view.editing.save();
  if (seen === null) {
    return null;
  }
  const about = textIn(seen.slides, place);
  const selection = savedWords(about, view.part);
  if (selection === null) {
    return { suggestion: null, about, problem: ASK_PROBLEMS.WORDS_CHANGED };
  }
  const asked = { seen, slide_index: slide, language, path, selection };
  const suggestion = await rewordSlide(view.projectId, { ...asked, ...wanted });
  return { suggestion, about, problem: null };
}

const NOTHING: Answer = { suggestion: null, about: "", problem: null };

/** The answer as it can still be used on the text there is now. */
function onText(answer: Answer, now: string): Answer {
  const moved = answer.suggestion !== null && answer.about !== now;
  return moved ? { ...NOTHING, problem: ASK_PROBLEMS.WORDS_CHANGED } : answer;
}

/** Asks the writer for other words in one text; using them is an ordinary edit. */
export function useAskWriter(input: AskInput): Asking {
  const { view, place } = input;
  const { editing } = view;
  const [asking, setAsking] = useState(false);
  const [answer, setAnswer] = useState(NOTHING);
  const explain = useExplain(input);
  const { suggestion, problem } = onText(answer, textIn(editing.slides, place));

  const ask: Asking["ask"] = async (wish, feedback) => {
    setAsking(true);
    setAnswer(NOTHING);
    try {
      setAnswer((await answerOf(input, { wish, feedback })) ?? NOTHING);
    } catch (error) {
      setAnswer({ ...NOTHING, problem: explain(error) });
    } finally {
      setAsking(false);
    }
  };

  return {
    asking,
    suggestion,
    problem,
    ask,
    use: () => {
      if (suggestion) {
        editing.replace(place, suggestion.text);
        setAnswer(NOTHING);
      }
    },
    forget: () => setAnswer(NOTHING),
  };
}
