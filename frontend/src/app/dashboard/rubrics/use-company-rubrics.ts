"use client";

import { useRef } from "react";
import { useTranslations } from "next-intl";
import { HTTP_STATUS } from "@/constants/api";
import { ResourceRequestError } from "@/lib/use-resource-collection";
import {
  useRubrics,
  type QualityRubric,
  type QualityRubricCreatePayload,
} from "@/modules/quality";

type Rubrics = Omit<ReturnType<typeof useRubrics>, "update"> & {
  update: (
    id: string,
    data: QualityRubricCreatePayload,
  ) => Promise<QualityRubric>;
};
type Translate = (key: string) => string;

/** What the page says about a refusal; the API answers with codes. */
const REFUSALS: Readonly<Record<string, string>> = {
  rubric_not_found: "gone",
  company_rubric_limit_reached: "limit",
  only_a_company_has_these_rubrics: "otherStudio",
};
const TOO_OFTEN = "tooOften";

function refusalOf({
  status,
  detail,
}: ResourceRequestError): string | undefined {
  return status === HTTP_STATUS.TOO_MANY_REQUESTS
    ? TOO_OFTEN
    : REFUSALS[detail ?? ""];
}

/** The refusal in words; none for what the form or the dialog says itself. */
function inWords(error: unknown, t: Translate): unknown {
  if (!(error instanceof ResourceRequestError)) {
    return error;
  }
  const key = refusalOf(error);
  return new ResourceRequestError(error.message, {
    status: error.status,
    detail: key === undefined ? undefined : t(key),
  });
}

function isGone(error: unknown): boolean {
  return (
    error instanceof ResourceRequestError &&
    error.status === HTTP_STATUS.NOT_FOUND
  );
}

/** The studio's rubric first, then the company's own, the oldest first. */
function inOrder(rubrics: readonly QualityRubric[]): QualityRubric[] {
  return [...rubrics].sort(
    (a, b) =>
      Number(b.is_default) - Number(a.is_default) ||
      a.created_at.localeCompare(b.created_at),
  );
}

/**
 * The rubrics of the company at work, with refusals in words. What somebody wrote in
 * a rubric that is gone is stored as a new one when they save it again.
 */
export function useCompanyRubrics(): Rubrics {
  const t = useTranslations("rubrics.company.refused");
  const collection = useRubrics("company");
  const gone = useRef(new Set<string>());

  const create = async (
    data: QualityRubricCreatePayload,
  ): Promise<QualityRubric> => {
    try {
      return await collection.create(data);
    } catch (error) {
      throw inWords(error, t);
    }
  };
  return {
    ...collection,
    rubrics: inOrder(collection.rubrics),
    create,
    update: async (id, data) => {
      if (gone.current.has(id)) {
        return create(data);
      }
      try {
        return await collection.update(id, data);
      } catch (error) {
        if (isGone(error)) {
          gone.current.add(id);
          void collection.refetch();
        }
        throw inWords(error, t);
      }
    },
    delete: async (id) => {
      try {
        return await collection.delete(id);
      } catch (error) {
        if (!isGone(error)) {
          throw inWords(error, t);
        }
        await collection.refetch();
        return true;
      }
    },
  };
}
