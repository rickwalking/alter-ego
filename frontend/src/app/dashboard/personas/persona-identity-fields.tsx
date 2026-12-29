"use client";

import { useTranslations } from "next-intl";
import { NeonInput } from "@/components/atoms/neon-input";
import {
  invalidProps,
  NeonLabelledField,
} from "@/components/molecules/neon-labelled-field";
import {
  CLOSING_GOALS,
  CLOSING_LANGUAGES,
  CLOSING_MAX,
  PUBLIC_NAME_MAX,
  type PublicIdentityDraft,
} from "@/schemas/persona";
import { PersonaPhotoField } from "./persona-photo-field";

const PARTS = ["name", "handle", "website"] as const;

interface PersonaIdentityFieldsProps {
  identity: PublicIdentityDraft;
  errorOf: (field: string) => string | undefined;
  onChange: (change: Partial<PublicIdentityDraft>) => void;
}

function ClosingFields({
  identity: { closing },
  errorOf,
  onChange,
}: Readonly<PersonaIdentityFieldsProps>): React.ReactElement {
  const t = useTranslations("personas.form.identity");
  return (
    <fieldset className="flex flex-col gap-3">
      <legend className="mb-1 text-xs text-text-muted">{t("closing")}</legend>
      <p className="text-[11px] text-text-dim">{t("closingHint")}</p>
      {CLOSING_LANGUAGES.flatMap((language) =>
        CLOSING_GOALS.map((goal) => {
          const id = `persona-closing-${language}-${goal}`;
          const error = errorOf(`closing.${language}.${goal}`);
          const own = closing[language];
          return (
            <NeonLabelledField
              key={id}
              id={id}
              label={[t(`goals.${goal}`), t(`languages.${language}`)].join(
                ", ",
              )}
              error={error}
            >
              <NeonInput
                id={id}
                lang={language}
                maxLength={CLOSING_MAX}
                value={own[goal]}
                {...invalidProps(id, error)}
                onChange={({ target }) =>
                  onChange({
                    closing: {
                      ...closing,
                      [language]: { ...own, [goal]: target.value },
                    },
                  })
                }
              />
            </NeonLabelledField>
          );
        }),
      )}
    </fieldset>
  );
}

/** How the persona signs: name, handle, site, photo and closing sentences. */
export function PersonaIdentityFields(
  props: Readonly<PersonaIdentityFieldsProps>,
): React.ReactElement {
  const t = useTranslations("personas.form.identity");
  const { identity, errorOf, onChange } = props;
  return (
    <section
      aria-labelledby="persona-identity"
      className="flex flex-col gap-3 border-t border-[var(--color-neon-card-border)] pt-4"
    >
      <h3 id="persona-identity" className="text-sm font-semibold">
        {t("title")}
      </h3>
      <p className="text-sm text-text-muted">{t("hint")}</p>
      {PARTS.map((part) => {
        const id = `persona-public-${part}`;
        const error = errorOf(part);
        return (
          <NeonLabelledField key={part} id={id} label={t(part)} error={error}>
            <NeonInput
              id={id}
              maxLength={part === "name" ? PUBLIC_NAME_MAX : undefined}
              value={identity[part]}
              {...invalidProps(id, error)}
              onChange={({ target }) => onChange({ [part]: target.value })}
            />
          </NeonLabelledField>
        );
      })}
      <PersonaPhotoField
        photo={identity.photo}
        onChange={(photo) => onChange({ photo })}
      />
      <ClosingFields {...props} />
    </section>
  );
}
