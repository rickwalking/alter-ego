"use client";

import { useId } from "react";
import { useTranslations } from "next-intl";
import { NeonButton } from "@/components/atoms/neon-button";
import { NeonInput } from "@/components/atoms/neon-input";
import type { SlideSignature } from "@/schemas/slide-look";
import {
  cleaned,
  isSigned,
  LONGEST,
  NOT_SIGNED,
  withSignature,
} from "../lib/signature";
import type { EditorPartProps } from "../types";
import type { SignatureFieldProps } from "../types-signature";
import { SignaturePhoto } from "./signature-photo";

function SignatureField({
  part,
  written,
  own,
  onChange,
}: Readonly<SignatureFieldProps>): React.ReactElement {
  const t = useTranslations("slideEditor.signature");
  const id = useId();
  const change = (typed: string): void => {
    const value = cleaned(part, typed);
    onChange(part, value === own ? null : value);
  };
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm">
        {t(part)}
      </label>
      <NeonInput
        id={id}
        value={written ?? own}
        maxLength={LONGEST[part]}
        placeholder={t("leftOut")}
        className="h-11 text-base lg:h-10 lg:text-sm"
        onChange={(event) => change(event.target.value)}
      />
    </div>
  );
}

/** Who signs the last slide, for this carousel only. */
export function SignatureControls({
  view,
}: Readonly<EditorPartProps>): React.ReactElement | null {
  const t = useTranslations("slideEditor.signature");
  const titleId = useId();
  const { slide, editing } = view;
  const { server } = editing;
  if (!isSigned(server, slide.index)) {
    return null;
  }
  const own = server.signature;
  const written = slide.look.signature ?? NOT_SIGNED;
  const change = (part: Partial<SlideSignature>, control?: string): void =>
    editing.restyle({
      slide: slide.index,
      change: (look) => ({
        ...look,
        signature: withSignature(look.signature, part),
      }),
      control,
    });
  const write: SignatureFieldProps["onChange"] = (part, value) =>
    change({ [part]: value }, `signature ${part}`);
  return (
    <section
      aria-labelledby={titleId}
      className="mt-5 border-t border-[var(--color-neon-card-border)] pt-4"
    >
      <h3 id={titleId} className="text-sm font-semibold">
        {t("title")}
      </h3>
      <p className="mt-1 text-sm text-text-muted">{t("hint")}</p>
      <fieldset
        disabled={view.readOnly}
        className="mt-3 flex min-w-0 flex-col gap-4"
      >
        {(["name", "handle"] as const).map((part) => (
          <SignatureField
            key={part}
            part={part}
            written={written[part]}
            own={own[part]}
            onChange={write}
          />
        ))}
        {own.website === null ? null : (
          <SignatureField
            part="website"
            written={written.website}
            own={own.website}
            onChange={write}
          />
        )}
        <SignaturePhoto
          view={view}
          photo={written.photo}
          onChange={(photo) => change({ photo })}
        />
        {slide.look.signature === null ? null : (
          <NeonButton
            variant="ghost"
            className="h-11 self-start lg:h-9"
            onClick={() => change(NOT_SIGNED)}
          >
            {t("reset")}
          </NeonButton>
        )}
      </fieldset>
    </section>
  );
}
