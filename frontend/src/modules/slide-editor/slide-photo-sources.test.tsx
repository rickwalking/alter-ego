/** Gherkin: tests/features/more-photo-sources-ae0812.feature */
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import type { FoundPhoto, FoundPhotos } from "@/schemas/slide-picture";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PHOTOS = `*${API_ENDPOINTS.SLIDE_EDITOR_PHOTOS(EDITED_PROJECT)}`;
const PRINTS = ["f0", "0f", "cc", "33"].map((sign) => sign.repeat(32));

let asked: Record<string, string>[];
let taken: unknown[];
let found: FoundPhotos;

const photo = (source: string, name: string, at: number): FoundPhoto => ({
  source,
  title: `${source}-${name}`,
  name,
  small: "data:image/webp;base64,AA==",
  print: PRINTS[at] ?? "",
  credit: {
    author: "Ana Reis",
    licence: source === "pexels" ? "Pexels" : "CC0",
    page: `https://${source}.test/${name}`,
  },
});
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const uses = (): Promise<HTMLElement[]> =>
  screen.findAllByRole("button", { name: /^Use the photo/ });

async function search(): Promise<void> {
  const api = new SlideEditorApi();
  api.picturePlaces = [1];
  api.serve();
  server.use(
    http.get(PHOTOS, ({ request }) => {
      const wanted = Object.fromEntries(new URL(request.url).searchParams);
      asked.push(wanted);
      const photos = found.photos.filter(
        ({ source }) => source === (wanted.source ?? source),
      );
      return HttpResponse.json(
        wanted.after === undefined
          ? { ...found, photos }
          : { ...found, after: null, photos: [photo("nasa", "Again", 0)] },
      );
    }),
    http.post(PHOTOS, async ({ request }) => {
      taken.push(await request.json());
      return HttpResponse.json({ picture: `${"a".repeat(32)}.webp` });
    }),
  );
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press("Look");
  await userEvent.click(
    await screen.findByRole("button", { name: "Change the picture" }),
  );
  await press("Free photos");
  await userEvent.type(screen.getByLabelText("Who or what?"), "Coffee{Enter}");
  await uses();
}

beforeEach(() => {
  asked = [];
  taken = [];
  found = {
    photos: [photo("pexels", "Cup", 0), photo("openverse", "Beans", 1)],
    after: null,
    sources: ["commons", "pexels", "openverse"],
    silent: [],
    asks_for_rights: false,
  };
});

// Scenario: Photos of several libraries
it("names the library of each photo and links to it", async () => {
  await search();
  expect(asked).toEqual([{ name: "Coffee", language: "en" }]);
  const cup = screen.getByRole("link", { name: /^Cup: See/ });
  const item = cup.closest("li") as HTMLElement;
  expect(within(item).getAllByText("Pexels")).toHaveLength(2);
  expect(within(item).getByText("Ana Reis")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Openverse" })).toHaveAttribute(
    "href",
    "https://openverse.org",
  );
  expect(screen.queryByRole("link", { name: "NASA" })).toBeNull();
  expect(screen.getByText(/does not endorse/)).toBeInTheDocument();
  await press("Use the photo Beans, by Ana Reis");
  await waitFor(() =>
    expect(taken).toEqual([
      { source: "openverse", title: "openverse-Beans", rights_known: false },
    ]),
  );
});

// Scenario: Only one library
it("shows one library, and all again without a new question", async () => {
  await search();
  await press("Pexels");
  await waitFor(async () => expect(await uses()).toHaveLength(1));
  expect(asked.at(-1)).toEqual({
    name: "Coffee",
    language: "en",
    source: "pexels",
  });
  expect(screen.queryByText(/does not endorse/)).toBeNull();
  await press("All");
  await waitFor(async () => expect(await uses()).toHaveLength(2));
  expect(asked).toHaveLength(2);
});

// Scenario: A library did not answer
it("names the library that did not answer and asks it again", async () => {
  found.silent = [{ source: "commons", why: "photos_unreachable" }];
  await search();
  expect(screen.getByText(/^Wikimedia Commons did not answer/)).toBeVisible();
  expect(await uses()).toHaveLength(2);
  await press("Ask Wikimedia Commons again");
  await waitFor(() => expect(asked.at(-1)?.source).toBe("commons"));
});

// Scenario: A library takes no more searches
it("does not offer to ask a library that had enough", async () => {
  found.silent = [{ source: "openverse", why: "photos_used_up" }];
  await search();
  expect(
    screen.getByText("No more searches for now: Openverse."),
  ).toBeVisible();
  expect(screen.queryByRole("button", { name: /^Ask .* again$/ })).toBeNull();
});

// Scenario: The same photo again
it("shows a photo of a later answer once", async () => {
  found.after = "nasa:1";
  await search();
  await press("Show more photos");
  await waitFor(() => expect(asked.at(-1)?.after).toBe("nasa:1"));
  await waitFor(() =>
    expect(screen.queryByRole("button", { name: /Show more/ })).toBeNull(),
  );
  expect(await uses()).toHaveLength(2);
});
