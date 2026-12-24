"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import {
  USER_PASSWORD_FIELD,
  USER_PASSWORD_MIN_LENGTH,
  USER_ROLE_EDITOR,
} from "@/constants/admin-users";
import { useDeployment } from "@/components/providers";
import {
  adminErrorKey,
  type CreateFieldErrors,
  CREATE_FIELD_MESSAGE_KEYS,
  createFieldErrors,
  isPasswordTooShort,
} from "@/lib/admin-user-errors";
import { responseErrorBody } from "@/lib/response-error";
import { CreatePasswordField } from "./create-password-field";
import { DialogDoneButton } from "./dialog-done-button";
import { UserCompanySelect } from "./user-company";
import {
  DIALOG_MUTED_TEXT_CLASS,
  UserDialogActions,
  UserDialogShell,
  useDialogStatus,
  UserRoleSelect,
} from "./user-dialog-parts";
import { UserFormField } from "./user-form-field";

const CREATE_USERS_URL = "/api/admin/users";
const AUTOCOMPLETE_EMAIL = "email";
const AUTOCOMPLETE_NAME = "name";

interface CreateUserDialogProps {
  onClose: () => void;
  onSuccess: () => void;
}

/** What the create request ended in: a success, or keys to translate. */
type CreateOutcome =
  | { ok: true; tempPassword?: string }
  | { ok: false; fields: CreateFieldErrors; messageKey?: string };

/** POST the new user; a failure comes back as message keys, never English text. */
async function requestCreateUser(
  payload: Record<string, string>,
): Promise<CreateOutcome> {
  const response = await fetch(CREATE_USERS_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  if (response.ok) {
    const data = (await response.json()) as { temp_password?: string };
    return { ok: true, tempPassword: data.temp_password };
  }
  const body = await responseErrorBody(response);
  return {
    ok: false,
    fields: createFieldErrors(response.status, body),
    messageKey: adminErrorKey(response.status, body),
  };
}

/** Fields left empty are not sent: the API then uses its own default. */
function buildPayload(
  fields: Record<string, string>,
  optional: Record<string, string>,
): Record<string, string> {
  const filled = Object.entries(optional).filter(([, value]) => value !== "");
  return { ...fields, ...Object.fromEntries(filled) };
}

/** The create result, with the note that the user must change the password. */
function CreatedMessage({ message }: Readonly<{ message: string }>) {
  const t = useTranslations("admin");
  return (
    <>
      <p>{message}</p>
      <p className="mt-1">{t("createMustChangeNote")}</p>
    </>
  );
}

/**
 * The create-user dialog. Once the user is created it shows the result (with
 * the one-time temporary password when the API generated one) and only its
 * "Done" button closes it: Escape and the backdrop are ignored, so the
 * password cannot be dismissed by accident. Before and after creating, it
 * says the new user must change the password at the first sign-in.
 */
export function CreateUserDialog({
  onClose,
  onSuccess,
}: Readonly<CreateUserDialogProps>) {
  const t = useTranslations("admin");
  const fieldId = useId();
  const { switchable } = useDeployment();
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<string>(USER_ROLE_EDITOR);
  const [company, setCompany] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<CreateFieldErrors>({});
  const status = useDialogStatus();
  const fieldError = (key?: string): string | undefined =>
    key === undefined ? undefined : t(key, { min: USER_PASSWORD_MIN_LENGTH });

  const chooseCompany = (key: string): void => {
    setCompany(key);
    if (key !== "") setRole(USER_ROLE_EDITOR);
  };

  const showOutcome = (outcome: CreateOutcome): void => {
    if (!outcome.ok) {
      setFieldErrors(outcome.fields);
      const hasFieldErrors = Object.keys(outcome.fields).length > 0;
      if (!hasFieldErrors)
        status.setError(t(outcome.messageKey ?? "createError"));
      return;
    }
    status.setSuccess(
      outcome.tempPassword
        ? t("createSuccessWithPassword", { password: outcome.tempPassword })
        : t("createSuccess"),
    );
  };

  const handleSubmit = async (e: React.SubmitEvent) => {
    e.preventDefault();
    if (isPasswordTooShort(password)) {
      setFieldErrors({
        [USER_PASSWORD_FIELD]: CREATE_FIELD_MESSAGE_KEYS[USER_PASSWORD_FIELD],
      });
      return;
    }
    setFieldErrors({});
    status.begin();
    try {
      const fields = { email, full_name: fullName, role };
      showOutcome(
        await requestCreateUser(buildPayload(fields, { password, company })),
      );
    } catch {
      status.setError(t("createError"));
    } finally {
      status.finish();
    }
  };

  const ignoreClose = (): void => undefined;
  const succeeded = status.success !== "";

  return (
    <UserDialogShell
      title={t("createUserTitle")}
      onClose={succeeded ? ignoreClose : onClose}
      error={status.error}
      success={
        succeeded ? <CreatedMessage message={status.success} /> : undefined
      }
    >
      {succeeded && <DialogDoneButton onDone={onSuccess} />}
      {!succeeded && (
        <form
          method="post"
          onSubmit={(e) => {
            void handleSubmit(e);
          }}
          className="mt-4 space-y-4"
        >
          <p className={DIALOG_MUTED_TEXT_CLASS}>
            {t("createUserDescription")}
          </p>

          <UserFormField
            id={`${fieldId}-email`}
            label={t("emailLabel")}
            type="email"
            value={email}
            onChange={setEmail}
            autoComplete={AUTOCOMPLETE_EMAIL}
            error={fieldError(fieldErrors.email)}
          />

          <UserFormField
            id={`${fieldId}-full-name`}
            label={t("fullNameLabel")}
            type="text"
            value={fullName}
            onChange={setFullName}
            autoComplete={AUTOCOMPLETE_NAME}
            error={fieldError(fieldErrors.full_name)}
          />

          {switchable && (
            <UserCompanySelect value={company} onChange={chooseCompany} />
          )}

          <UserRoleSelect
            value={role}
            onChange={setRole}
            disabled={company !== ""}
          />

          <CreatePasswordField
            id={`${fieldId}-password`}
            value={password}
            onChange={setPassword}
            error={fieldError(fieldErrors.password)}
          />

          <UserDialogActions
            onClose={onClose}
            isLoading={status.isLoading}
            label={t("create")}
            loadingLabel={t("creating")}
          />
        </form>
      )}
    </UserDialogShell>
  );
}
