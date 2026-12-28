/** Gherkin: tests/features/asked-pictures-ae0754.feature */
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import type { Backdrop } from "@/schemas/slide-look";
import type { PictureRequest } from "@/schemas/slide-picture";
import { server } from "@/test/mocks/server";
import { EDITED_PROJECT, SlideEditorApi } from "@/test/slide-editor-api";
import { renderWithProviders } from "@/test/utils";
import { SlideEditorPage } from "./index";
import { NEW_BACKDROP } from "./look-constants";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const PATIENT = { timeout: 9000 };
const LONG_TEST = 15_000;
const DRAWN = `${"c".repeat(32)}.jpg`;
const SMALL = "data:image/webp;base64,UklGRg==";
const REQUESTS = `*${API_ENDPOINTS.SLIDE_EDITOR_PICTURE_REQUESTS(EDITED_PROJECT)}`;
let api: SlideEditorApi;
let sent: unknown[];

const button = (name: string | RegExp): HTMLElement =>
  screen.getByRole("button", { name });
const press = (name: string | RegExp): Promise<void> =>
  userEvent.click(button(name));
const wish = (): HTMLElement => screen.getByLabelText("What should it show?");
const backdropOf = (index: number): Backdrop | null | undefined =>
  api.slides.find((slide) => slide.index === index)?.look.backdrop;

function request(change: Partial<PictureRequest> = {}): PictureRequest {
  return {
    id: "one",
    slide_index: 1,
    state: "ready",
    wish: "a padlock on a desk",
    style: "cinematic",
    said: "",
    problem: null,
    picture: DRAWN,
    small: SMALL,
    ...change,
  };
}

const failed = (change: Partial<PictureRequest>): PictureRequest =>
  request({ state: "failed", picture: null, small: null, ...change });

function answered(change: Partial<PictureRequest>): void {
  api.requested = { ...api.requested, requests: [request(change)] };
}

async function open(readable = true): Promise<void> {
  api.serve();
  if (!readable) {
    server.use(
      http.get(REQUESTS, () => HttpResponse.json({}, { status: 500 }), {
        once: true,
      }),
    );
  }
  renderWithProviders(
    <SlideEditorPage projectId={EDITED_PROJECT} fontClassName="font" />,
  );
  await screen.findByRole("heading", { name: "Seguro de vida" });
  await press("Look");
}

async function openForm(): Promise<void> {
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Ask for a new picture" }),
  );
}

beforeEach(() => {
  api = new SlideEditorApi();
  api.picturePlaces = [1, 2];
  sent = [];
});

// Scenario: The new picture is offered first
it(
  "offers the picture when it is drawn, and changes nothing before",
  async () => {
    await openForm();
    server.use(
      http.post(REQUESTS, async (call) => {
        sent.push(await call.request.json());
        api.requested = {
          ...api.requested,
          requests: [request({ state: "reading", picture: null, small: null })],
        };
        return HttpResponse.json(api.requested, { status: 202 });
      }),
    );
    const styles = screen.getByLabelText("Style");
    expect(styles).toHaveValue("comic_neon");
    expect(styles.querySelectorAll("option")).toHaveLength(7);
    expect(styles).toHaveTextContent("Editorial photo");
    expect(button(/^Ask the designer/)).toBeDisabled();
    await userEvent.type(wish(), "  a padlock on a desk ");
    await userEvent.selectOptions(styles, "cinematic");
    await press(/^Ask the designer/);
    expect(await screen.findByText(/is reading your/)).toBeInTheDocument();
    expect(sent).toEqual([
      {
        slide_index: 1,
        wish: "a padlock on a desk",
        style: "cinematic",
        picture: null,
      },
    ]);
    expect(screen.queryByLabelText("What should it show?")).toBeNull();

    answered({ state: "drawing", picture: null, small: null });
    expect(
      await screen.findByText(/is drawing/, {}, PATIENT),
    ).toBeInTheDocument();
    answered({});
    expect(
      await screen.findByRole("img", { name: "The new picture" }, PATIENT),
    ).toHaveAttribute("src", SMALL);
    expect(backdropOf(1)).toBeNull();
  },
  LONG_TEST,
);

// Scenario: The new picture is used
it("puts the picture on this slide only, and can undo it", async () => {
  api.slides = api.slides.map((slide) => ({
    ...slide,
    look: { ...slide.look, backdrop: { ...NEW_BACKDROP, zoom: 180 } },
  }));
  answered({});
  await open();
  await userEvent.click(
    await screen.findByRole("button", { name: "Use on this slide" }),
  );
  await waitFor(
    () => expect(backdropOf(1)).toEqual({ ...NEW_BACKDROP, picture: DRAWN }),
    PATIENT,
  );
  expect(backdropOf(2)?.picture).toBeNull();
  expect(button("Ask for a new picture")).toBeInTheDocument();
  await press("Undo");
  await waitFor(() => expect(backdropOf(1)?.zoom).toBe(180), PATIENT);
});

// Scenario: What was not done
// Scenario: Ask again
it("says what was left out, and takes another wish", async () => {
  answered({ said: "I left out the famous person." });
  await open();
  expect(
    await screen.findByText("I left out the famous person."),
  ).toBeInTheDocument();
  await press("Ask again");
  expect(wish()).toHaveValue("");
  expect(screen.getByLabelText("Style")).toHaveValue("cinematic");
  expect(screen.queryByText("I left out the famous person.")).toBeNull();
});

// Scenario: The designer asks back
it("shows the question above the same wish", async () => {
  api.requested.requests = [
    failed({ state: "question", said: "Which padlock?" }),
  ];
  await open();
  expect(await screen.findByText("Which padlock?")).toBeInTheDocument();
  expect(screen.getByText("the designer asks")).toBeInTheDocument();
  expect(wish()).toHaveValue("a padlock on a desk");
  await press("Cancel");
  expect(screen.queryByText("Which padlock?")).toBeNull();
  expect(button("Ask for a new picture")).toBeInTheDocument();
});

// Scenario: The picture was not drawn
it.each([
  ["picture_not_drawn_here", /came from elsewhere/],
  ["interrupted", /was interrupted/],
  ["something_new", /was not sent/],
])("says why nothing was drawn: %s", async (problem, words) => {
  api.requested.requests = [failed({ problem })];
  await open();
  expect(await screen.findByText(words)).toBeInTheDocument();
  expect(wish()).toHaveValue("a padlock on a desk");
});

// Scenario: The wish is refused
it.each([
  [409, "too_many_pictures_waiting", /Three pictures/],
  [429, null, /Wait a minute/],
  [500, null, /was not sent/],
])("keeps the words when refused: %s %s", async (status, detail, words) => {
  await openForm();
  server.use(
    http.post(REQUESTS, () => HttpResponse.json({ detail }, { status })),
  );
  await userEvent.type(wish(), "a padlock");
  await press(/^Ask the designer/);
  expect(await screen.findByRole("alert")).toHaveTextContent(words);
  expect(wish()).toHaveValue("a padlock");
});

// Scenario: Few pictures are left
it.each([
  [6, null, true],
  [1, /is left for this carousel/, true],
  [0, /No new pictures are left/, false],
])("tells how many are left: %s", async (left, words, can) => {
  api.requested = { ...api.requested, left };
  await openForm();
  fireEvent.change(wish(), { target: { value: "a padlock" } });
  expect(screen.queryByText(words ?? /left for this/) !== null).toBe(
    words !== null,
  );
  expect((button(/^Ask the designer/) as HTMLButtonElement).disabled).toBe(
    !can,
  );
});

// Scenario: The answers cannot be read
it("can read the answers again", async () => {
  await open(false);
  expect(
    await screen.findByText(/you asked for could not be read/),
  ).toBeInTheDocument();
  await press("Try again");
  expect(
    await screen.findByRole("button", { name: "Ask for a new picture" }),
  ).toBeInTheDocument();
});

// Scenario: No place for a picture
it("asks for none where the slide shows none", async () => {
  api.picturePlaces = [2];
  await open();
  expect(button("Black and white")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /a new picture/ })).toBeNull();
  fireEvent.click(button(/^Slide 2/));
  expect(
    await screen.findByRole("button", { name: "Ask for a new picture" }),
  ).toBeInTheDocument();
});
