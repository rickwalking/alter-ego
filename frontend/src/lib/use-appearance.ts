"use client";

import { useSyncExternalStore } from "react";
import { useDeployment } from "@/components/providers";
import {
  APPEARANCE_COOKIE,
  APPEARANCE_COOKIE_MAX_AGE,
  appearanceOf,
  type Appearance,
} from "@/constants/theme";

const listeners = new Set<() => void>();

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

function shown(): Appearance {
  return appearanceOf(document.documentElement.dataset.appearance);
}

/** Shows an appearance at once and remembers it in this browser. */
export function chooseAppearance(appearance: Appearance): void {
  document.documentElement.dataset.appearance = appearance;
  document.cookie = `${APPEARANCE_COOKIE}=${appearance}; path=/; max-age=${APPEARANCE_COOKIE_MAX_AGE}; SameSite=Lax`;
  for (const listener of listeners) {
    listener();
  }
}

/** The appearance on the screen. The page carries it, so every switch agrees. */
export function useAppearance(): Appearance {
  const { appearance } = useDeployment();
  return useSyncExternalStore(subscribe, shown, () => appearance);
}
