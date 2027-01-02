"use client";

import type { ReactNode } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import type { NeonDeleteConfirmProps } from "@/components/molecules/neon-delete-confirm";
import { NeonEntityWorkspace } from "@/components/molecules/neon-entity-workspace";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { useEntityEditor } from "@/lib/use-entity-editor";
import { RubricForm } from "@/app/dashboard/rubrics/rubric-form";
import { CompanyRubricNote } from "@/app/dashboard/rubrics/company-rubric-note";
import { RubricList } from "@/app/dashboard/rubrics/rubric-list";
import { useCompanyRubrics } from "@/app/dashboard/rubrics/use-company-rubrics";
import { useOfCompany } from "@/app/dashboard/rubrics/use-of-company";
import {
  useRubrics,
  type QualityRubric,
  type QualityRubricCreatePayload,
} from "@/modules/quality";

const PAGE_FONT_FAMILY = "Inter, system-ui, sans-serif";
/** Narrower side padding on a phone so the rubric cards keep their width. */
const PAGE_CONTENT_CLASS = "page-content px-4 py-6 sm:px-8";

function PlusIcon(): React.ReactElement {
  return (
    <svg
      width="14"
      height="14"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.5"
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <path d="M12 5v14" strokeLinecap="round" />
      <path d="M5 12h14" strokeLinecap="round" />
    </svg>
  );
}

interface RubricsScreenProps {
  collection: Pick<
    ReturnType<typeof useCompanyRubrics>,
    "rubrics" | "loading" | "error" | "create" | "update" | "delete"
  >;
  deleteT: NeonDeleteConfirmProps["t"];
  /** What is said over the list. */
  about?: ReactNode;
}

function RubricsScreen({
  collection,
  deleteT,
  about,
}: Readonly<RubricsScreenProps>): React.ReactElement {
  const t = useTranslations("rubrics.page");
  const editor = useEntityEditor<QualityRubric, QualityRubricCreatePayload>(
    collection,
  );

  return (
    <div
      className="flex-1 text-white relative"
      style={{ fontFamily: PAGE_FONT_FAMILY }}
    >
      <NeonTopBar
        title={t("title")}
        breadcrumb={[{ label: t("breadcrumb") }]}
        actions={
          editor.showingList && (
            <NeonButton
              size="sm"
              onClick={editor.listActions.onCreate}
              icon={<PlusIcon />}
            >
              {t("new")}
            </NeonButton>
          )
        }
      />

      <div className={PAGE_CONTENT_CLASS}>
        <NeonEntityWorkspace
          editor={editor}
          deleteT={deleteT}
          list={
            <>
              {about}
              <RubricList
                rubrics={collection.rubrics}
                loading={collection.loading}
                failed={collection.error !== null}
                {...editor.listActions}
              />
            </>
          }
          renderForm={(rubric) => (
            <RubricForm
              rubric={rubric}
              copied={editor.copied}
              {...editor.formActions}
            />
          )}
        />
      </div>
    </div>
  );
}

/** The owner's own rubrics. */
function PersonalRubrics(): React.ReactElement {
  const deleteT = useTranslations("rubrics.delete");
  return <RubricsScreen collection={useRubrics()} deleteT={deleteT} />;
}

/** The studio's rubric and the company's own. */
function CompanyRubrics(): React.ReactElement {
  const tCompany = useTranslations("rubrics.company");
  const deleteT = useTranslations("rubrics.company.delete");
  const { rubrics, ...collection } = useCompanyRubrics();
  const named = rubrics.map((rubric) =>
    rubric.is_default ? { ...rubric, name: tCompany("studioName") } : rubric,
  );
  return (
    <RubricsScreen
      collection={{ ...collection, rubrics: named }}
      deleteT={deleteT}
      about={
        <>
          <p className="mb-2 max-w-3xl text-sm text-text-muted">
            {tCompany("about")}
          </p>
          <CompanyRubricNote />
        </>
      }
    />
  );
}

export default function RubricsPage(): React.ReactElement {
  return useOfCompany() ? <CompanyRubrics /> : <PersonalRubrics />;
}
