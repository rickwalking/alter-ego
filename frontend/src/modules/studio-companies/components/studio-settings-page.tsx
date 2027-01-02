"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { LoadProblem } from "@/components/molecules/load-problem";
import { NeonTopBar } from "@/components/organisms/neon-top-bar";
import { ASK_AGAIN } from "../constants";
import {
  useSaveStudioAnswers,
  useStudioAnswers,
} from "../hooks/use-studio-answers";
import { problemOf } from "../lib/problem";
import type {
  StudioSettingsFormProps,
  StudioSettingsPageProps,
} from "../types";
import { SlideExample } from "./slide-example";
import { StudioFields } from "./studio-fields";

const SKELETON_HEIGHT = 420;

function StudioSettingsForm({
  stored,
  asksAgain,
}: Readonly<StudioSettingsFormProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.settings");
  const [answers, setAnswers] = useState(stored);
  const [doubted, setDoubted] = useState(asksAgain);
  const save = useSaveStudioAnswers();
  return (
    <div className="grid items-start gap-12 lg:grid-cols-[minmax(0,1fr)_330px] lg:gap-16">
      <form
        method="post"
        className="flex max-w-xl flex-col gap-6"
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate(answers, {
            onError: (error) => {
              if (problemOf(error) === ASK_AGAIN) setDoubted(true);
            },
          });
        }}
      >
        <p className="max-w-prose text-text-muted">{t("intro")}</p>
        <StudioFields
          answers={answers}
          asksAgain={doubted}
          onChange={(next) => {
            save.reset();
            setAnswers(next);
          }}
        />
        <div className="flex flex-wrap items-center gap-4">
          <NeonButton type="submit" loading={save.isPending}>
            {t("save")}
          </NeonButton>
          <p role="status" className="text-sm text-text-muted">
            {save.isSuccess ? t("saved") : ""}
          </p>
        </div>
        {save.isError && (
          <p role="alert" className="text-sm text-neon-red">
            {t(problemOf(save.error) === ASK_AGAIN ? "askedAgain" : "failed")}
          </p>
        )}
      </form>
      <aside className="lg:sticky lg:top-24">
        <SlideExample answers={answers} />
      </aside>
    </div>
  );
}

/** Where a company changes the answers its studio was set up with. */
export function StudioSettingsPage({
  asksAgain = false,
}: Readonly<StudioSettingsPageProps>): React.ReactElement {
  const t = useTranslations("studioCompanies.settings");
  const { data, isPending, isFetching, refetch } = useStudioAnswers();
  return (
    <div className="flex-1 text-text-primary">
      <NeonTopBar title={t("title")} />
      <div className="mx-auto max-w-[1160px] px-4 py-8 md:px-8 md:py-10">
        {isPending && <NeonSkeleton height={SKELETON_HEIGHT} />}
        {data && <StudioSettingsForm stored={data} asksAgain={asksAgain} />}
        {!data && !isPending && (
          <LoadProblem
            what="studio"
            retrying={isFetching}
            onRetry={() => void refetch()}
          />
        )}
      </div>
    </div>
  );
}
