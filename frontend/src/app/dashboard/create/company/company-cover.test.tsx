/** Gherkin: tests/features/company-cover-choice-ae0815.feature */
import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { NextIntlClientProvider } from "next-intl";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import pt from "@/i18n/locales/pt.json";
import { ApiError } from "@/lib/api-client";
import { INSURANCE_PROFILE } from "@/test/company-profile";
import { server } from "@/test/mocks/server";
import { CompanyCreateForm } from "./company-create-form";

const m = vi.hoisted(() => ({
  create: vi.fn<(payload: unknown) => Promise<{ id: string }>>(),
}));

vi.unmock("next-intl");
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("@/modules/editorial", () => ({
  useCreateCarousel: () => ({ mutateAsync: m.create, isPending: false }),
}));
vi.mock("@/modules/studio-team", () => ({
  AutopilotDefaultSwitch: () => null,
}));

const COPY = pt.companyCreate;
const COVER = COPY.cover;
const CHOICE = pt.slideEditor.pictureChoice;
const PERSON = `${"a".repeat(32)}.webp`;
const FREE = `${"b".repeat(32)}.jpg`;
const SMALL = "data:image/webp;base64,AA==";
const UNPROCESSABLE = 422;
const PHOTOS = `*${API_ENDPOINTS.SLIDE_EDITOR_PHOTOS("new-cover")}`;
const UPLOAD = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_UPLOAD("new-cover")}`;
const CREDIT = {
  author: "Ana Reis",
  licence: "CC BY 4.0",
  page: "https://commons.wikimedia.org/wiki/File:Ada.jpg",
};
const FOUND = {
  source: "commons",
  title: "File:Ada.jpg",
  name: "File:Ada.jpg",
  print: "0".repeat(32),
  small: SMALL,
  credit: CREDIT,
};
let searched: string[];
let taken: unknown[];
let rights: unknown[];

const choose = (name: string): Promise<void> =>
  userEvent.click(screen.getByRole("radio", { name: new RegExp(`^${name}`) }));
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(screen.getByRole("button", { name }));
const submit = (): HTMLElement =>
  screen.getByRole("button", { name: COPY.submit });
const agree = (): Promise<void> =>
  userEvent.click(
    screen.getByRole("checkbox", { name: CHOICE.library.confirm }),
  );
const upload = (): HTMLElement => screen.getByLabelText(CHOICE.upload);

async function create(): Promise<unknown> {
  await userEvent.click(submit());
  await waitFor(() => expect(m.create).toHaveBeenCalledOnce());
  return m.create.mock.lastCall?.[0];
}

async function sendPerson(): Promise<void> {
  await choose(COVER.sources.person.name);
  await press(COVER.choose);
  await agree();
  await userEvent.upload(
    upload(),
    new File(["x"], "ana.jpg", { type: "image/jpeg" }),
  );
}

beforeEach(async () => {
  m.create.mockReset().mockResolvedValue({ id: "new-id" });
  searched = [];
  taken = [];
  rights = [];
  server.use(
    http.get(PHOTOS, ({ request }) => {
      searched.push(new URL(request.url).searchParams.get("name") ?? "");
      return HttpResponse.json({
        photos: [FOUND],
        after: null,
        sources: ["commons"],
        silent: [],
        asks_for_rights: true,
      });
    }),
    http.post(PHOTOS, async ({ request }) => {
      taken.push(await request.json());
      return HttpResponse.json({ picture: FREE, credit: CREDIT, small: SMALL });
    }),
    http.post(UPLOAD, async ({ request }) => {
      rights.push((await request.formData()).get("rights_known"));
      return HttpResponse.json({ picture: PERSON, credit: null, small: SMALL });
    }),
  );
  const client = new QueryClient();
  const wrapper = ({
    children,
  }: Readonly<{ children: ReactNode }>): React.ReactElement => (
    <NextIntlClientProvider locale="pt" messages={pt}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </NextIntlClientProvider>
  );
  render(<CompanyCreateForm profile={INSURANCE_PROFILE} />, { wrapper });
  await userEvent.type(
    screen.getByRole("textbox", { name: COPY.topicLabel }),
    "Carência",
  );
});

describe("the cover of a company's carousel", () => {
  // Scenario: The design makes the cover until a photo is chosen
  it("starts with the cover of the design", async () => {
    const group = screen.getByRole("group", { name: COVER.label });
    const [first, ...others] = within(group).getAllByRole("radio");
    expect(first).toBeChecked();
    expect(first).toHaveAccessibleName(
      new RegExp(`^${COVER.sources.design.name}`),
    );
    expect(others).toHaveLength(2);
    expect(await create()).not.toHaveProperty("cover");
  });

  // Scenario: A photo of a person
  it("takes a photo of a person somebody answers for", async () => {
    await choose(COVER.sources.person.name);
    await press(COVER.choose);
    expect(screen.getByText(COVER.rights)).toBeVisible();
    expect(upload()).toBeDisabled();
    await userEvent.keyboard("{Escape}");
    await sendPerson();
    expect(await screen.findByText(COVER.ready)).toBeVisible();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.getByRole("img", { name: COVER.chosen })).toHaveAttribute(
      "src",
      SMALL,
    );
    expect(rights).toEqual(["true"]);
    expect(await create()).toMatchObject({ cover: PERSON });
  });

  // Scenario: A photo of a free library
  it("finds a photo of a free library when asked", async () => {
    await choose(COVER.sources.library.name);
    await press(COVER.choose);
    await userEvent.type(screen.getByLabelText(CHOICE.library.label), "Ada");
    expect(searched).toEqual([]);
    await userEvent.keyboard("{Enter}");
    const photo = await screen.findByRole("button", { name: /Ada.*Ana Reis/ });
    expect(searched).toEqual(["Ada"]);
    expect(m.create).not.toHaveBeenCalled();
    expect(photo).toBeDisabled();
    await agree();
    await userEvent.click(photo);
    expect(
      await screen.findByText(
        COVER.readyWithAuthor.replace("{author}", CREDIT.author),
      ),
    ).toBeVisible();
    expect(taken).toEqual([
      { source: "commons", title: "File:Ada.jpg", rights_known: true },
    ]);
    expect(await create()).toMatchObject({ cover: FREE });
  });

  // Scenario: No photo chosen yet
  it("waits for the photo", async () => {
    expect(submit()).toBeEnabled();
    await choose(COVER.sources.person.name);
    expect(screen.getByText(COVER.missing)).toBeVisible();
    expect(submit()).toBeDisabled();
    await choose(COVER.sources.design.name);
    expect(submit()).toBeEnabled();
  });

  // Scenario: Each source keeps its photo
  it("keeps the photo of each source", async () => {
    await sendPerson();
    await screen.findByText(COVER.ready);
    await choose(COVER.sources.library.name);
    expect(screen.getByText(COVER.missing)).toBeVisible();
    await choose(COVER.sources.person.name);
    expect(screen.getByText(COVER.ready)).toBeVisible();
    await choose(COVER.sources.design.name);
    expect(await create()).not.toHaveProperty("cover");
  });

  // Scenario: The photo cannot be used
  it.each([
    [{ detail: "creator_asset_animated" }, 400, CHOICE.problems.notAPicture],
    [{ detail: "other" }, 500, CHOICE.coverFailed],
  ])("says why a photo is refused", async (body, status, text) => {
    server.use(http.post(UPLOAD, () => HttpResponse.json(body, { status })));
    await sendPerson();
    expect(await screen.findByRole("alert")).toHaveTextContent(text);
    expect(screen.getByRole("dialog")).toBeVisible();
  });

  // Scenario: The photo is no longer kept
  it.each([
    ["cover_picture_gone", pt.create.errors.coverPhotoGone],
    ["cover_not_a_choice_in_this_studio", pt.create.errors.coverNotAChoice],
  ])("explains %s", async (code, text) => {
    const refusal = new ApiError(UNPROCESSABLE, "refused");
    refusal.detail = code;
    m.create.mockRejectedValue(refusal);
    await sendPerson();
    await screen.findByText(COVER.ready);
    await create();
    expect(await screen.findByRole("alert")).toHaveTextContent(text);
  });
});
