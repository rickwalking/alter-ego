"use client";

import { useEffect } from "react";

import { listenForActivity } from "@/lib/user-activity";
import { followOtherPages, renewSignIn } from "../lib/sign-in-renewal";

const RENEW_EVERY_MS = 300_000;
const RETRY_AFTER_MS = 60_000;

/**
 * Keeps a person who is using the page signed in: what they do renews the session,
 * at most every five minutes. Without any activity it ends by itself, and the API
 * asks for the password again 12 hours after it was entered.
 */
export function useSignInRenewal(): void {
  useEffect(() => {
    let nextAt = 0;
    const renew = async (): Promise<void> => {
      if (!(await renewSignIn())) {
        nextAt = Date.now() + RETRY_AFTER_MS;
      }
    };
    const unfollow = followOtherPages();
    const unlisten = listenForActivity(() => {
      if (Date.now() < nextAt) {
        return;
      }
      nextAt = Date.now() + RENEW_EVERY_MS;
      void renew();
    });
    return () => {
      unlisten();
      unfollow();
    };
  }, []);
}
