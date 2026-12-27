"use client";

import { useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import {
  AUTH_LOGIN_REDIRECT_PARAM,
  LOGIN_ERROR_INVALID_CREDENTIALS,
  LOGIN_ERROR_PARAM,
  LOGIN_ERROR_SESSION_EXPIRED,
  LOGIN_ERROR_CODE_USER_INACTIVE,
  LOGIN_ERROR_TOO_MANY_ATTEMPTS,
} from "@/constants/auth";
import { HTTP_STATUS } from "@/constants/api";
import { sanitizeLoginRedirect } from "@/modules/identity";
import { formText } from "@/lib/form-text";
import { errorBodyCode, responseErrorBody } from "@/lib/response-error";

export interface LoginController {
  error: string;
  isLoading: boolean;
  handleSubmit: (e: React.SubmitEvent<HTMLFormElement>) => Promise<void>;
}

const HTTP_TOO_MANY_REQUESTS = 429;
const HTTP_UNPROCESSABLE = 422;

/** The names of the fields of the sign-in form. */
export const LOGIN_FIELDS = { EMAIL: "email", PASSWORD: "password" } as const;

const LOGIN_ERROR_KEY = "loginError";
const SERVER_UNREACHABLE_KEY = "serverUnreachable";

/**
 * The `auth` message key of a failed sign-in: rate-limited, a server or proxy
 * failure (5xx), fields the API could not read (422), a deactivated account (its stable `code`), else invalid
 * credentials. The API's English `detail` is never shown.
 */
async function loginFailureKey(response: Response): Promise<string> {
  if (response.status === HTTP_TOO_MANY_REQUESTS) {
    return "tooManyAttempts";
  }
  if (response.status === HTTP_UNPROCESSABLE) {
    return "loginIncomplete";
  }
  if (response.status >= HTTP_STATUS.INTERNAL_SERVER_ERROR) {
    return SERVER_UNREACHABLE_KEY;
  }
  const code = errorBodyCode(await responseErrorBody(response));
  return code === LOGIN_ERROR_CODE_USER_INACTIVE
    ? "accountDeactivated"
    : LOGIN_ERROR_KEY;
}

function useSessionExpiredNotice(setError: (message: string) => void) {
  const t = useTranslations("auth");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const notice = params.get(LOGIN_ERROR_PARAM);
    if (notice === LOGIN_ERROR_SESSION_EXPIRED) {
      setError(t("sessionExpired"));
    }
    if (notice === LOGIN_ERROR_INVALID_CREDENTIALS) {
      setError(t("loginError"));
    }
    if (notice === LOGIN_ERROR_TOO_MANY_ATTEMPTS) {
      setError(t("tooManyAttempts"));
    }
  }, [setError, t]);
}

export function useLogin(): LoginController {
  const t = useTranslations("auth");
  const router = useRouter();
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  useSessionExpiredNotice(setError);

  const handleSubmit = async (e: React.SubmitEvent<HTMLFormElement>) => {
    e.preventDefault();
    const email = formText(e.currentTarget, LOGIN_FIELDS.EMAIL);
    const password = formText(e.currentTarget, LOGIN_FIELDS.PASSWORD);
    setError("");
    setIsLoading(true);

    try {
      const response = await fetch("/api/auth/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        setError(t(await loginFailureKey(response)));
        return;
      }

      const params = new URLSearchParams(window.location.search);
      const redirectTo = sanitizeLoginRedirect(
        params.get(AUTH_LOGIN_REDIRECT_PARAM),
      );
      router.push(redirectTo);
      router.refresh();
    } catch {
      setError(t(SERVER_UNREACHABLE_KEY));
    } finally {
      setIsLoading(false);
    }
  };

  return {
    error,
    isLoading,
    handleSubmit,
  };
}
