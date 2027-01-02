/**
 * Custom hook for managing quality rubrics
 */

import {
  useResourceCollection,
  type ResourceCollection,
} from "@/lib/use-resource-collection";
import type {
  QualityRubric,
  QualityRubricCreatePayload,
  QualityRubricUpdatePayload,
} from "@/modules/quality/types";

type RubricsCollection = Omit<
  ResourceCollection<
    QualityRubric,
    QualityRubricCreatePayload,
    QualityRubricUpdatePayload
  >,
  "items"
> & { rubrics: QualityRubric[] };

/** Whose rubrics: the owner's own studio, or the company at work. */
const PATHS = {
  personal: "rubrics",
  company: "business-profile/rubrics",
} as const;

/** The rubrics collection (list, create, update, delete). */
export function useRubrics(
  whose: keyof typeof PATHS = "personal",
): RubricsCollection {
  const { items, ...rest } = useResourceCollection<
    QualityRubric,
    QualityRubricCreatePayload,
    QualityRubricUpdatePayload
  >({
    path: PATHS[whose],
    noun: "rubric",
  });
  return { rubrics: items, ...rest };
}
