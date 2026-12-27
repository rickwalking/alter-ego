"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { cn } from "@/lib/utils";
import {
  API_FIELD,
  apiTexts,
} from "@/modules/publishing/distribution/lib/copy-editor-state";
import { CaptionEditor, countHashtags } from "../caption-editor";
import { CopySaveBar } from "../copy-save-bar";
import { CopyVersionList } from "../copy-version-list";
import { CopyTextButton } from "../copy-text-button";
import { TextButton } from "./channel-block";
import type {
  TextFactsProps,
  TextLimits,
  TextPanelProps,
  TextRecordProps,
} from "./types";

function isOver(text: string, limits: TextLimits): boolean {
  return (
    text.length > limits.characters ||
    countHashtags(text) > (limits.hashtags ?? Infinity)
  );
}

/** How long the text is, and how many hashtags it has where they are limited. */
function TextFacts({
  text,
  limits,
}: Readonly<TextFactsProps>): React.ReactElement {
  const t = useTranslations("reviewPage.texts");
  const hashtags = countHashtags(text);
  const red = "font-semibold text-neon-red";
  return (
    <>
      <span className={cn(text.length > limits.characters && red)}>
        {t("characters", { count: text.length, max: limits.characters })}
      </span>
      {limits.hashtags ? (
        <span className={cn(hashtags > limits.hashtags && red)}>
          {t("hashtags", { count: hashtags, max: limits.hashtags })}
        </span>
      ) : null}
    </>
  );
}

/** How long the text is, and its earlier versions when they are asked for. */
function TextRecord({
  text,
  limits,
  field,
  history,
  editor,
}: Readonly<TextRecordProps>): React.ReactElement {
  const t = useTranslations("reviewPage.texts");
  const [shows, setShows] = useState(false);
  const count = history.versions.filter(
    (version) => version.field === API_FIELD[field],
  ).length;
  return (
    <>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-text-muted">
        <TextFacts text={text} limits={limits} />
        {count > 0 ? (
          <TextButton onClick={() => setShows((shown) => !shown)}>
            {t(shows ? "hideVersions" : "versions", { count })}
          </TextButton>
        ) : null}
      </div>
      {shows ? (
        <CopyVersionList
          history={history}
          fields={[API_FIELD[field]]}
          blocked={editor.isDirty([field])}
          current={apiTexts(editor.saved)}
        />
      ) : null}
    </>
  );
}

/** A text to read, with its length, its versions and the way to change it. */
export function TextPanel({
  editor,
  field,
  history,
  names,
  limits,
  note,
}: Readonly<TextPanelProps>): React.ReactElement {
  const t = useTranslations("reviewPage.texts");
  const [opened, setOpened] = useState(false);
  const text = editor.draft[field];
  const dirty = editor.isDirty([field]);
  const editing = editor.canSave && (opened || dirty);
  const save = async (): Promise<void> => {
    await editor.save([field]);
    setOpened(false);
  };
  return (
    <div className="grid gap-6 md:grid-cols-[minmax(0,68ch)_auto] md:justify-between">
      <div className="min-w-0 space-y-3.5">
        {note ? <p className="text-sm text-text-muted">{note}</p> : null}
        {editing ? (
          <>
            <CaptionEditor
              value={text}
              onChange={(next) => editor.setText(field, next)}
              maxChars={limits.characters}
              placeholder={names.placeholder}
              ariaLabel={names.label}
            />
            <CopySaveBar
              dirty={dirty}
              status={editor.status}
              invalid={isOver(text, limits)}
              onSave={save}
            />
          </>
        ) : (
          <p className="whitespace-pre-wrap break-words">
            {text || <span className="text-text-muted">{names.empty}</span>}
          </p>
        )}
        <TextRecord
          text={text}
          limits={limits}
          field={field}
          history={history}
          editor={editor}
        />
      </div>
      <div className="flex flex-wrap items-start gap-2 md:self-start">
        {editor.canSave ? (
          <NeonButton
            variant="outline"
            onClick={() => {
              editor.setText(field, editor.saved[field]);
              setOpened(!editing);
            }}
          >
            {editing ? t("discard") : names.edit}
          </NeonButton>
        ) : null}
        <CopyTextButton
          text={text}
          label={t("copy")}
          disabled={dirty || text.length === 0}
        />
      </div>
    </div>
  );
}
