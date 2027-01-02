/** Gherkin: tests/features/company-screens-ae0803.feature */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { API_ENDPOINTS } from "@/constants/api";
import en from "@/i18n/locales/en.json";
import { ApiError } from "@/lib/api-client";
import { fireEvent, render, screen, waitFor } from "@/test/utils";
import { COLOR_PAIRS, NO_INSURANCE } from "./constants";
import { GuestPage, StudioSettingsPage } from "./index";
import { sentBody } from "./test-data";

const { apiCall, apiCallNoContent } = vi.hoisted(() => ({
  apiCall:
    vi.fn<
      (url: string, schema: unknown, init?: RequestInit) => Promise<unknown>
    >(),
  apiCallNoContent: vi.fn<(url: string, init?: RequestInit) => Promise<void>>(),
}));
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
  apiCallNoContent,
}));

const T = en.studioCompanies;
const TOKEN = "secret-token";
const PASSWORD = "a-long-enough-one";
const INVITATION = {
  name: "Bia Doces",
  email: "bia@example.com",
  invited_by: "Pedro",
  expires_at: "2099-01-05T12:00:00Z",
};
const ANSWERS = {
  name: "Bia Doces",
  handle: "bia.doces",
  about: "bolos de festa",
  audience: "quem vai fazer uma festa",
  speaker: "person",
  colors: COLOR_PAIRS[1],
  insurance: NO_INSURANCE,
};
const assign = vi.fn<(url: string) => void>();

function openLink(token: string): void {
  vi.stubGlobal("location", {
    origin: "http://localhost:3000",
    hash: token && `#${token}`,
    assign,
  });
}

function write(label: string, value: string): void {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function answerAll(password: string): void {
  write(T.setup.handle, "bia.doces");
  write(T.setup.about, ANSWERS.about);
  write(T.setup.audience, ANSWERS.audience);
  write(T.setup.speaker, "person");
  fireEvent.click(screen.getByRole("radio", { name: T.insurance.no }));
  fireEvent.click(screen.getByRole("button", { name: "Colors 2" }));
  write(T.guest.password, password);
  fireEvent.click(screen.getByRole("button", { name: T.guest.submit }));
}

/** The link works; setting up answers with `accept`. */
function invited(accept: () => Promise<unknown>): void {
  apiCall.mockImplementation((url) =>
    url === API_ENDPOINTS.INVITATION_READ
      ? Promise.resolve(INVITATION)
      : accept(),
  );
}

function setUps(): readonly unknown[][] {
  return apiCall.mock.calls.filter(
    ([url]) => url === API_ENDPOINTS.INVITATION_ACCEPT,
  );
}

beforeEach(() => {
  apiCall.mockReset();
  apiCallNoContent.mockReset().mockResolvedValue(undefined);
  assign.mockReset();
  openLink(TOKEN);
});
afterEach(() => vi.unstubAllGlobals());

describe("an invited person", () => {
  // Scenario: An invited person sets their studio up
  it("sets the studio up and is signed in", async () => {
    invited(() => Promise.resolve({ email: INVITATION.email }));
    render(<GuestPage />);
    expect(await screen.findByLabelText(T.setup.name)).toHaveValue("Bia Doces");
    expect(screen.getByText(/Pedro invited you/)).toBeInTheDocument();
    answerAll(PASSWORD);
    await waitFor(() =>
      expect(assign).toHaveBeenCalledWith("/dashboard/create"),
    );
    const [setUp] = setUps();
    expect(sentBody(setUp)).toEqual({
      token: TOKEN,
      answers: ANSWERS,
      password: PASSWORD,
    });
    expect(setUp?.[2]).toMatchObject({ credentials: "omit" });
    expect(apiCallNoContent.mock.calls[0]?.[0]).toBe(API_ENDPOINTS.AUTH_LOGIN);
  });

  it("goes to the sign-in page when signing in does not work", async () => {
    invited(() => Promise.resolve({ email: INVITATION.email }));
    apiCallNoContent.mockRejectedValue(new Error("down"));
    render(<GuestPage />);
    await screen.findByLabelText(T.setup.name);
    answerAll(PASSWORD);
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/login"));
  });

  it("shows the name and the topic on the example", async () => {
    invited(() => Promise.resolve(null));
    render(<GuestPage />);
    await screen.findByLabelText(T.setup.name);
    expect(screen.getByText(T.setup.example.title)).toBeInTheDocument();
    write(T.setup.about, "bolos de festa");
    expect(screen.getByText("bolos de festa")).toBeInTheDocument();
  });

  // Scenario: A short password
  it("sends nothing with a short password", async () => {
    invited(() => Promise.resolve(null));
    render(<GuestPage />);
    await screen.findByLabelText(T.setup.name);
    answerAll("short");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "At least 12 characters.",
    );
    expect(setUps()).toHaveLength(0);
  });

  it("keeps the answers when the studio was not set up", async () => {
    invited(() => Promise.reject(new ApiError(409, "no", "user_email_exists")));
    render(<GuestPage />);
    await screen.findByLabelText(T.setup.name);
    answerAll(PASSWORD);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      T.guest.problems.user_email_exists,
    );
    expect(screen.getByLabelText(T.setup.about)).toHaveValue(ANSWERS.about);
    expect(assign).not.toHaveBeenCalled();
  });

  // Scenario: A link that does not work
  it("asks nothing for an address without a code", async () => {
    openLink("");
    render(<GuestPage />);
    expect(await screen.findByText(T.guest.noLinkTitle)).toBeInTheDocument();
    expect(apiCall).not.toHaveBeenCalled();
  });

  it("says to ask for another link", async () => {
    apiCall.mockRejectedValue(new ApiError(404, "no", "invitation_not_valid"));
    render(<GuestPage />);
    expect(
      await screen.findByText(T.guest.problems.invitation_not_valid),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: T.guest.alreadyIn }),
    ).toHaveAttribute("href", "/login");
  });

  it("can try again when the invitation did not open", async () => {
    apiCall.mockRejectedValueOnce(new ApiError(500, "down"));
    render(<GuestPage />);
    const again = await screen.findByRole("button", { name: T.guest.retry });
    invited(() => Promise.resolve(null));
    fireEvent.click(again);
    expect(await screen.findByLabelText(T.setup.name)).toBeInTheDocument();
  });
});

describe("the settings of a studio", () => {
  // Scenario: The person changes their studio later
  it("sends the changed answers", async () => {
    apiCall.mockResolvedValue({ ...ANSWERS, speaker: "company" });
    render(<StudioSettingsPage />);
    expect(await screen.findByLabelText(T.setup.name)).toHaveValue("Bia Doces");
    write(T.setup.handle, " ");
    write(T.setup.colors.main, "#112233");
    fireEvent.click(screen.getByRole("button", { name: T.settings.save }));
    expect(await screen.findByText(T.settings.saved)).toBeInTheDocument();
    const saved = apiCall.mock.calls.find(([, , init]) => init);
    expect(saved?.[0]).toBe(API_ENDPOINTS.BUSINESS_PROFILE_ANSWERS);
    expect(sentBody(saved)).toEqual({
      ...ANSWERS,
      speaker: "company",
      handle: null,
      colors: { ...ANSWERS.colors, main: "#112233" },
    });
  });

  it("says that nothing was saved", async () => {
    apiCall.mockImplementation((_url, _schema, init) =>
      init ? Promise.reject(new Error("down")) : Promise.resolve(ANSWERS),
    );
    render(<StudioSettingsPage />);
    fireEvent.click(
      await screen.findByRole("button", { name: T.settings.save }),
    );
    expect(await screen.findByText(T.settings.failed)).toBeInTheDocument();
  });

  it("offers to read the answers again", async () => {
    apiCall.mockRejectedValueOnce(new Error("down"));
    render(<StudioSettingsPage />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    apiCall.mockResolvedValue(ANSWERS);
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByLabelText(T.setup.name)).toBeInTheDocument();
  });
});
