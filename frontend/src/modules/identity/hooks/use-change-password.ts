"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";

import { DEFAULT_LOGIN_REDIRECT } from "@/constants/auth";
import { formText } from "@/lib/form-text";
import { authKeys } from "../queries";
import {
  passwordFormError,
  submitPasswordChange,
} from "../lib/change-password";
import type {
  ChangePasswordController,
  PasswordChangeErrorKey,
  PasswordChangeValues,
} from "../types";

/** The names of the fields of the change-password form. */
export const PASSWORD_FIELD_NAMES = {
  current: "password-current",
  next: "password-next",
  confirm: "password-confirm",
} as const satisfies Record<keyof PasswordChangeValues, string>;

function valuesOf(form: HTMLFormElement): PasswordChangeValues {
  return {
    current: formText(form, PASSWORD_FIELD_NAMES.current),
    next: formText(form, PASSWORD_FIELD_NAMES.next),
    confirm: formText(form, PASSWORD_FIELD_NAMES.confirm),
  };
}

/**
 * The change-password form: validates, sends, then refreshes the session.
 * After a forced change (`forced`) everything refused until then is asked for
 * again, and the user is sent on to the dashboard; a
 * normal change shows a success message and clears the form.
 */
export function useChangePassword(forced: boolean): ChangePasswordController {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [errorKey, setErrorKey] = useState<PasswordChangeErrorKey | null>(null);
  const [succeeded, setSucceeded] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const finishSuccess = async (form: HTMLFormElement): Promise<void> => {
    await queryClient.invalidateQueries(
      forced ? {} : { queryKey: authKeys.currentUser() },
    );
    form.reset();
    setSucceeded(true);
    if (forced) {
      router.replace(DEFAULT_LOGIN_REDIRECT);
    }
  };

  const handleSubmit = async (
    event: React.SubmitEvent<HTMLFormElement>,
  ): Promise<void> => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = valuesOf(form);
    setSucceeded(false);
    const invalid = passwordFormError(values);
    setErrorKey(invalid);
    if (invalid !== null) {
      return;
    }
    setIsLoading(true);
    const refused = await submitPasswordChange(values);
    setIsLoading(false);
    setErrorKey(refused);
    if (refused === null) {
      await finishSuccess(form);
    }
  };

  return { errorKey, succeeded, isLoading, handleSubmit };
}
