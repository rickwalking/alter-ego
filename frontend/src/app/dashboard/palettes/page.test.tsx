import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@/test/utils";
import en from "@/i18n/locales/en.json";
import PalettesPage from "./page";

const hooks = vi.hoisted(() => ({
  catalog: vi.fn(),
  archive: vi.fn(),
}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));
vi.mock("@/modules/palette", () => {
  const idle = { mutate: vi.fn(), isPending: false };
  return {
    usePaletteCatalog: hooks.catalog,
    useArchivePalette: hooks.archive,
    useCreatePalette: () => idle,
    useUpdatePalette: () => idle,
  };
});

const T = en.palettes;
const COLORS = {
  primary: "#112233",
  accent: "#445566",
  background: "#000000",
  mode: "dark",
};
const custom = (id: string) => ({ ...COLORS, id, name: id, keywords: [] });
const CATALOG = {
  custom: [custom("Mine"), custom("Other")],
  roots: [{ ...COLORS, key: "root", label_en: "Root", label_pt: "Raiz" }],
};

function answer(patch: object): void {
  hooks.catalog.mockReturnValue({
    data: undefined,
    isLoading: false,
    error: null,
    ...patch,
  });
}

describe("the palettes page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    answer({ data: CATALOG });
    hooks.archive.mockReturnValue({ mutate: vi.fn(), isPending: false });
  });

  // Scenario: The first load shows the shape of the content
  it("shows shapes while the palettes load", () => {
    answer({ isLoading: true });
    render(<PalettesPage />);
    expect(screen.getByTestId("loading-palettes")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  // Scenario: A failed load is not a loading sign
  it("shows the error without the shapes", () => {
    answer({ error: new Error("down") });
    render(<PalettesPage />);
    expect(screen.getByRole("alert")).toHaveTextContent(T.error.load);
    expect(screen.queryByTestId("loading-palettes")).not.toBeInTheDocument();
  });

  // Scenario: A failed refresh keeps the content and says so
  it("keeps the palettes when loading again fails", () => {
    answer({ data: CATALOG, error: new Error("down") });
    render(<PalettesPage />);
    expect(screen.getByRole("alert")).toBeVisible();
    expect(screen.getByText("Mine")).toBeVisible();
  });

  // Scenario: Only the pressed button looks busy
  it("marks only the palette that is archived", () => {
    const mutate = vi.fn();
    hooks.archive.mockReturnValue({ mutate, isPending: false });
    const { rerender } = render(<PalettesPage />);
    const buttons = (): HTMLElement[] =>
      screen.getAllByRole("button", { name: T.archive.action });
    fireEvent.click(buttons()[0]!);
    fireEvent.click(buttons()[1]!);
    fireEvent.click(buttons()[0]!);
    expect(mutate).toHaveBeenCalledWith("Mine");
    hooks.archive.mockReturnValue({
      mutate,
      isPending: true,
      variables: "Mine",
    });
    rerender(<PalettesPage />);
    expect(buttons()[0]).toHaveAttribute("aria-busy", "true");
    expect(buttons()[1]).not.toHaveAttribute("aria-busy", "true");
    expect(buttons()[1]).toBeDisabled();
  });

  // Scenario: An error brings the button back
  it("says that the archiving failed", () => {
    hooks.archive.mockReturnValue({
      mutate: vi.fn(),
      isPending: false,
      isError: true,
    });
    render(<PalettesPage />);
    expect(screen.getByRole("alert")).toHaveTextContent(T.error.generic);
    for (const button of screen.getAllByRole("button", {
      name: T.archive.action,
    })) {
      expect(button).toBeEnabled();
    }
  });
});
