"use client";

import { useTranslations } from "next-intl";
import {
  NeonGridBackground,
  NeonScanlineOverlay,
} from "@/components/organisms";
import { BG_DEEP, TEXT } from "@/constants/neon";
import { SkipLink } from "@/components/atoms/skip-link";
import { MAIN_CONTENT_ID } from "@/constants/a11y";
import { usePersonalDeployment } from "@/components/providers";
import { CompanyLoginHeader, LoginFooter, LoginHeader } from "./login-chrome";
import { LoginForm } from "./login-form";
import { LoginHero } from "./login-hero";
import { useLogin } from "./use-login";

export default function LoginPage() {
  const t = useTranslations("auth");
  const login = useLogin();
  const personal = usePersonalDeployment();

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{
        background: BG_DEEP,
        color: TEXT,
        fontFamily: "Inter, system-ui, sans-serif",
      }}
    >
      <NeonGridBackground />
      <NeonScanlineOverlay />

      <SkipLink />
      {personal ? <LoginHeader /> : <CompanyLoginHeader />}

      <main
        id={MAIN_CONTENT_ID}
        tabIndex={-1}
        className="flex-1 flex items-center justify-center relative z-10 px-4"
      >
        <div style={{ width: "100%", maxWidth: "420px" }}>
          <LoginHero
            title={t("loginTitle")}
            subtitle={t("loginSubtitle")}
            showTag={personal}
          />
          <LoginForm {...login} />
        </div>
      </main>

      {personal && <LoginFooter />}

      <style>{`
        @keyframes grid-drift {
          0% { transform: rotateX(60deg) translateY(0); }
          100% { transform: rotateX(60deg) translateY(60px); }
        }
      `}</style>
    </div>
  );
}
