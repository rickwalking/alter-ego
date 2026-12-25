/** Gherkin: tests/features/company-logins-ae0692.feature */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DeploymentProvider } from "@/components/providers";
import { CreateUserDialog } from "./create-user-dialog";
import { EditUserDialog } from "./edit-user-dialog";
import type { UserItem } from "./user-dialog-parts";
import { UserCardList, UserTableView } from "./user-rows";

const COMPANY = "seguros-teste";
const NAME = "Seguros (teste)";
const OWN = "Pedro Marins";
const MEMBER: UserItem = {
  id: "u1",
  email: "ana@example.com",
  full_name: "Ana Souza",
  role: "editor",
  company: COMPANY,
  is_active: true,
  created_at: "2026-12-01T00:00:00Z",
};

const apiCall = vi.hoisted(() => vi.fn<(path: string) => Promise<unknown>>());
vi.mock("@/lib/api-client", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/api-client")>()),
  apiCall,
}));

function show(ui: React.ReactElement, switchable = true): void {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <DeploymentProvider personal switchable={switchable}>
        {ui}
      </DeploymentProvider>
    </QueryClientProvider>,
  );
}

function answerCreate(status: number, body: object): ReturnType<typeof vi.fn> {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function fillAndCreate(company?: string): Promise<void> {
  const user = userEvent.setup();
  show(<CreateUserDialog onClose={vi.fn()} onSuccess={vi.fn()} />);
  await screen.findByRole("option", { name: NAME });
  if (company) {
    await user.selectOptions(screen.getByLabelText("Role"), "admin");
    await user.selectOptions(screen.getByLabelText("Studio"), company);
    expect(screen.getByLabelText("Role")).toBeDisabled();
    expect(screen.getByLabelText("Role")).toHaveValue("editor");
  }
  await user.type(screen.getByLabelText("Email"), MEMBER.email);
  await user.type(screen.getByLabelText("Full name"), MEMBER.full_name);
  await user.click(screen.getByRole("button", { name: "Create" }));
}

function sentBody(fetchMock: ReturnType<typeof vi.fn>): unknown {
  const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
  return JSON.parse(init.body as string);
}

beforeEach(() => {
  apiCall.mockReset();
  apiCall.mockResolvedValue([
    { key: "pedro", display_name: OWN },
    { key: COMPANY, display_name: NAME },
  ]);
});
afterEach(() => vi.unstubAllGlobals());

describe("the studio of a new user", () => {
  // Scenario: Creating a user for a company
  it("sends the company and locks the role to editor", async () => {
    const fetchMock = answerCreate(201, { id: "u1" });
    await fillAndCreate(COMPANY);
    await screen.findByText("User created successfully.");
    expect(sentBody(fetchMock)).toEqual({
      email: MEMBER.email,
      full_name: MEMBER.full_name,
      role: "editor",
      company: COMPANY,
    });
  });

  // Scenario: Creating a user for the own studio
  it("sends no company for the own studio", async () => {
    const fetchMock = answerCreate(201, { id: "u1" });
    await fillAndCreate();
    await screen.findByText("User created successfully.");
    expect(sentBody(fetchMock)).not.toHaveProperty("company");
  });

  it.each([
    [409, "company_admin", "A company's user cannot be an administrator."],
    [422, "company_unknown", "This company is not available here."],
  ])("explains a %s %s answer", async (status, code, message) => {
    answerCreate(status, { detail: "x", code });
    await fillAndCreate(COMPANY);
    expect(await screen.findByRole("alert")).toHaveTextContent(message);
  });

  // Scenario: An installation without companies
  it("has no studio field without companies", () => {
    show(<CreateUserDialog onClose={vi.fn()} onSuccess={vi.fn()} />, false);
    expect(screen.queryByLabelText("Studio")).toBeNull();
    expect(apiCall).not.toHaveBeenCalled();
  });

  // Scenario: The companies cannot be listed
  it("says when the companies cannot be loaded", async () => {
    apiCall.mockRejectedValue(new Error("down"));
    show(<CreateUserDialog onClose={vi.fn()} onSuccess={vi.fn()} />);
    expect(
      await screen.findByText(/The companies could not be loaded/),
    ).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "Your studio" })).toBeVisible();
  });
});

describe("a company's user in the list", () => {
  const handlers = { onEdit: vi.fn(), onReset: vi.fn(), onDelete: vi.fn() };

  // Scenario: The user list shows the company
  it.each([UserTableView, UserCardList])("names the company", async (List) => {
    show(<List users={[MEMBER]} handlers={handlers} />);
    expect(await screen.findByText(NAME)).toBeInTheDocument();
  });

  it("shows the key of a company that is not listed", async () => {
    show(
      <UserTableView
        users={[{ ...MEMBER, company: "antiga" }]}
        handlers={handlers}
      />,
    );
    await waitFor(() => expect(apiCall).toHaveBeenCalled());
    expect(screen.getByText("antiga")).toBeInTheDocument();
  });

  it("keeps the role locked when editing", () => {
    show(
      <EditUserDialog user={MEMBER} onClose={vi.fn()} onSuccess={vi.fn()} />,
    );
    const role = screen.getByLabelText("Role");
    expect(role).toBeDisabled();
    expect(role).toHaveAccessibleDescription(
      "A company's user cannot be an administrator.",
    );
  });
});
