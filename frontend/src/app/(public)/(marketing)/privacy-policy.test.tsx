/** Gherkin: frontend/tests/features/public-privacy-page.feature */
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import en from "@/i18n/locales/en.json";
import pt from "@/i18n/locales/pt.json";
import * as portuguese from "./privacidade/page";
import { loadPolicy, PrivacyPolicy } from "./privacy-policy";
import * as english from "./privacy/page";

const VISITOR = "pt";
const requested: string[] = [];

vi.mock("next-intl/server", async () => {
  const { createTranslator } =
    await vi.importActual<typeof import("next-intl")>("next-intl");
  return {
    getTranslations: (
      options: string | { locale: "en" | "pt"; namespace: "privacy" },
    ) => {
      const { locale, namespace } =
        typeof options === "string"
          ? { locale: VISITOR, namespace: options as "privacy" }
          : options;
      requested.push(locale);
      return Promise.resolve(
        createTranslator({
          locale,
          messages: locale === "pt" ? pt : en,
          namespace,
        }),
      );
    },
  };
});

const POLICIES = [
  {
    page: portuguese,
    locale: "pt",
    lang: "pt-BR",
    path: "/privacidade",
    title: "Política de Privacidade",
    headings: [
      "O que é este site",
      "Quais dados são usados",
      "Agendamento de conversas",
      "Por quanto tempo",
      "Seus direitos (LGPD)",
    ],
    footer: "Privacidade",
    openTimes:
      "consulta os meus horários livres, sem enviar nada sobre você. O link leva o serviço e, se você escolheu um no chat, o horário",
    storesNothing: /Este site não guarda o agendamento/,
    video: "A conversa acontece no serviço de vídeo do Cal.com.",
    calendar: "O agendamento também é copiado para o meu Google Agenda.",
  },
  {
    page: english,
    locale: "en",
    lang: "en",
    path: "/privacy",
    title: "Privacy Policy",
    headings: [
      "What this site is",
      "What data is used",
      "Booking a call",
      "For how long",
      "Your rights",
    ],
    footer: "Privacy",
    openTimes:
      "asks it for my open times, without sending anything about you. The link carries the service and, if you picked one in the chat, the time",
    storesNothing: /This site does not store the booking/,
    video: "The call takes place on Cal.com's video service.",
    calendar: "The booking is also copied to my Google Calendar.",
  },
] as const;

describe.each(POLICIES)("the $locale privacy policy", (policy) => {
  async function open(): Promise<HTMLElement> {
    requested.length = 0;
    return render(<PrivacyPolicy {...await loadPolicy(policy.locale)} />)
      .container;
  }

  // Scenario: The privacy policy renders in Portuguese for every visitor
  // Scenario: The English privacy policy renders in English for every visitor
  it("renders in its own language with its sections", async () => {
    const container = await open();
    expect(
      screen.getByRole("heading", { level: 1, name: policy.title }),
    ).toBeInTheDocument();
    expect(
      screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent),
    ).toEqual(policy.headings);
    expect(container.querySelector("article")).toHaveAttribute(
      "lang",
      policy.lang,
    );
    expect(new Set(requested)).toEqual(new Set([policy.locale]));
  });

  // Scenario: The policy describes booking
  it("names the scheduler and the booking data", async () => {
    const container = await open();
    expect(container).toHaveTextContent("Cal.com, Inc.");
    expect(container).toHaveTextContent(/e-?mail/);
    expect(container).toHaveTextContent(policy.storesNothing);
    expect(container.querySelector('a[href="https://cal.com/privacy"]')).toBe(
      screen.getByRole("link", { name: /Cal\.com/ }),
    );
  });

  // Scenario: The policy says that the site asks for open times
  it("says that the site asks for open times and what the link carries", async () => {
    const container = await open();
    expect(container).toHaveTextContent(policy.openTimes);
  });

  // Scenario: The policy says where the call happens and where the booking goes
  it("names the video service and the calendar copy", async () => {
    const container = await open();
    expect(container).toHaveTextContent(policy.video);
    expect(container).toHaveTextContent(policy.calendar);
  });

  // Scenario: The only contact is the LinkedIn profile
  it("offers the LinkedIn profile as the only contact", async () => {
    const container = await open();
    expect(
      screen.getAllByRole("link", { name: "LinkedIn" })[0],
    ).toHaveAttribute(
      "href",
      "https://www.linkedin.com/in/pedro-marins-179971ba",
    );
    const text = container.textContent;
    expect(text).not.toMatch(/@[a-z0-9-]+\.[a-z]/i);
    expect(text).not.toMatch(/CNPJ|\d{2}\.\d{3}\.\d{3}\/\d{4}-\d{2}/);
    expect(container.querySelector('a[href^="mailto:"]')).toBeNull();
  });

  // Scenario: The footer is marked with the language it is written in
  it("marks the footer with the language of the policy", async () => {
    await open();
    expect(
      screen.getByRole("contentinfo").closest(`[lang="${policy.lang}"]`),
    ).not.toBeNull();
  });

  // Scenario: The marketing footer links the privacy policy
  it("ends with the marketing footer and its own privacy link", async () => {
    await open();
    expect(screen.getByRole("link", { name: policy.footer })).toHaveAttribute(
      "href",
      policy.path,
    );
  });

  it("has a title in its own language", async () => {
    expect((await policy.page.generateMetadata()).title).toBe(
      `${policy.title} · Pedro Marins`,
    );
  });
});
