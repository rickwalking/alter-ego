import { describe, expect, it } from "vitest";
import { render, screen } from "@/test/utils";
import { NeonSkeleton } from "@/components/atoms/neon-skeleton";
import { NeonSpinner } from "@/components/atoms/neon-spinner";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import {
  LoadingRegion,
  RefreshArea,
  SkeletonLine,
  SkeletonRepeat,
} from "./neon-loading";

const TEXTS = en.studioLoading;
const CONTENT = "The old content";

// Scenario: Screen readers hear one sentence
describe("LoadingRegion", () => {
  it("says what loads, once, and hides the shapes", () => {
    render(
      <LoadingRegion what="queue">
        <button type="button">a shape</button>
      </LoadingRegion>,
    );
    expect(screen.getAllByRole("status")).toHaveLength(1);
    expect(screen.getByRole("status")).toHaveTextContent(TEXTS.queue);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("marks only the shapes as busy, so the sentence is read out", () => {
    render(
      <LoadingRegion what="queue">
        <p>a shape</p>
      </LoadingRegion>,
    );
    expect(screen.getByText("a shape").parentElement).toHaveAttribute(
      "aria-busy",
      "true",
    );
    expect(screen.getByRole("status").closest("[aria-busy]")).toBeNull();
  });

  it("has every sentence in both languages", () => {
    expect(Object.keys(pt.studioLoading)).toEqual(Object.keys(TEXTS));
  });
});

// Scenario: A refresh keeps the content on the screen
describe("RefreshArea", () => {
  it("keeps the content and says that it is updating", () => {
    render(
      <RefreshArea refreshing>
        <p>{CONTENT}</p>
      </RefreshArea>,
    );
    expect(screen.getByText(CONTENT)).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent(TEXTS.updating);
  });

  it("shows only the content while nothing loads", () => {
    render(
      <RefreshArea refreshing={false}>
        <p>{CONTENT}</p>
      </RefreshArea>,
    );
    expect(screen.getByText(CONTENT)).toBeVisible();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});

describe("the shapes", () => {
  it("repeats a shape", () => {
    render(
      <SkeletonRepeat count={3}>
        <i data-testid="shape" />
      </SkeletonRepeat>,
    );
    expect(screen.getAllByTestId("shape")).toHaveLength(3);
  });

  it("keeps the height of the real line", () => {
    const { container } = render(<SkeletonLine height={24} width={90} />);
    expect(container.firstElementChild).toHaveStyle({ height: "24px" });
    expect(container.querySelector(".animate-pulse")).toHaveStyle({
      width: "90px",
    });
  });
});

// Scenario: Nothing moves for people who ask for less motion
describe("reduced motion", () => {
  it("stops the shapes and the spinner", () => {
    const { container } = render(
      <>
        <NeonSkeleton />
        <NeonSpinner />
      </>,
    );
    const moving = container.querySelectorAll('[class*="animate-"]');
    expect(moving.length).toBeGreaterThan(1);
    moving.forEach((element) => {
      expect(element).toHaveClass("motion-reduce:animate-none");
    });
  });
});
