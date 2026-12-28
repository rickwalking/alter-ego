/**
 * One list + create/update/delete hook for a REST collection
 * (personas and rubrics carried two copies of it). Error messages keep the
 * per-resource wording ("Failed to create persona").
 */
import { useCallback, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import { authenticatedFetch } from "@/lib/authenticated-fetch";
import { API_BASE } from "@/constants/api";
import { responseErrorDetail } from "@/lib/response-error";
import { useLoadOnChange, useLoadState } from "@/lib/use-load-state";

const FALLBACK_ERROR = "An error occurred";

/**
 * A failed collection request. ``message`` keeps the per-resource wording;
 * ``detail`` is the API's own sentence when it sent one (a string ``detail``),
 * so a form can show the server's reason next to its fields.
 */
export class ResourceRequestError extends Error {
  readonly detail: string | undefined;
  /** The HTTP status of the failed response (409 = still referenced, …). */
  readonly status: number;

  constructor(message: string, response: { detail?: string; status: number }) {
    super(message);
    this.name = "ResourceRequestError";
    this.detail = response.detail;
    this.status = response.status;
  }
}

export interface ResourceCollectionConfig {
  /** Collection path under the API base, e.g. "personas". */
  path: string;
  /** Singular noun used in error messages, e.g. "persona". */
  noun: string;
}

export interface ResourceCollection<T, C, U> {
  items: T[];
  /** The first load only: a refresh keeps the items on the screen. */
  loading: boolean;
  refreshing: boolean;
  error: string | null;
  refetch: () => Promise<void>;
  create: (data: C) => Promise<T>;
  update: (id: string, data: U) => Promise<T>;
  delete: (id: string) => Promise<boolean>;
}

/** The API's own sentence for a failed request when it sent one, else ``fallback``. */
export function requestErrorText(err: unknown, fallback: string): string {
  return err instanceof ResourceRequestError && err.detail
    ? err.detail
    : fallback;
}

async function sendJson<T>(
  url: string,
  init: RequestInit,
  failure: string,
): Promise<T> {
  const response = await authenticatedFetch(url, init);
  if (!response.ok) {
    throw new ResourceRequestError(failure, {
      detail: await responseErrorDetail(response),
      status: response.status,
    });
  }
  return (await response.json()) as T;
}

async function removeItem(url: string, failure: string): Promise<void> {
  const response = await authenticatedFetch(url, { method: "DELETE" });
  if (!response.ok) {
    throw new ResourceRequestError(failure, {
      detail: await responseErrorDetail(response),
      status: response.status,
    });
  }
}

async function fetchItems<T>(path: string): Promise<T[]> {
  const data = await sendJson<{ items: T[] }>(
    `${API_BASE}/${path}`,
    {},
    `Failed to fetch ${path}`,
  );
  return data.items;
}

type SetItems<T> = Dispatch<SetStateAction<T[]>>;

function mutations<T extends { id: string }, C, U>(
  { path, noun }: ResourceCollectionConfig,
  setItems: SetItems<T>,
): Pick<ResourceCollection<T, C, U>, "create" | "update" | "delete"> {
  const url = (id?: string): string =>
    id ? `${API_BASE}/${path}/${id}` : `${API_BASE}/${path}`;
  return {
    create: async (data) => {
      const init = { method: "POST", body: JSON.stringify(data) };
      const item = await sendJson<T>(url(), init, `Failed to create ${noun}`);
      setItems((prev) => [item, ...prev]);
      return item;
    },
    update: async (id, data) => {
      const init = { method: "PUT", body: JSON.stringify(data) };
      const item = await sendJson<T>(url(id), init, `Failed to update ${noun}`);
      setItems((prev) => prev.map((p) => (p.id === id ? item : p)));
      return item;
    },
    delete: async (id) => {
      await removeItem(url(id), `Failed to delete ${noun}`);
      setItems((prev) => prev.filter((p) => p.id !== id));
      return true;
    },
  };
}

function messageOf(err: unknown): string {
  return err instanceof Error ? err.message : FALLBACK_ERROR;
}

export function useResourceCollection<T extends { id: string }, C, U>(
  config: ResourceCollectionConfig,
): ResourceCollection<T, C, U> {
  const [items, setItems] = useState<T[]>([]);
  const { begin, finish, loading, refreshing } = useLoadState();
  const [error, setError] = useState<string | null>(null);

  const { path } = config;
  const refetch = useCallback(async (): Promise<void> => {
    begin();
    setError(null);
    try {
      setItems(await fetchItems<T>(path));
      finish(true);
    } catch (err) {
      setError(messageOf(err));
      finish(false);
    }
  }, [path, begin, finish]);

  useLoadOnChange(refetch);

  const reading = { loading, refreshing, error, refetch };
  return {
    items,
    ...reading,
    ...mutations<T, C, U>(config, setItems),
  };
}
