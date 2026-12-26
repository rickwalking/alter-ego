"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useTranslations } from "next-intl";
import { NeonConfirmDialog } from "@/components/molecules/neon-confirm-dialog";
import { DASHBOARD_ROUTES } from "@/constants/dashboard-routes";
import type { BackLinkProps } from "../types";

/** Back to the carousel; asks first when a change could not be saved. */
export function BackLink({
  projectId,
  unsaved,
}: Readonly<BackLinkProps>): React.ReactElement {
  const t = useTranslations("slideEditor.leave");
  const router = useRouter();
  const [asking, setAsking] = useState(false);
  const href = DASHBOARD_ROUTES.CREATE_WORKSPACE(projectId);
  return (
    <>
      <Link
        href={href}
        className="flex min-h-11 shrink-0 items-center text-sm hover:underline"
        onClick={(event) => {
          if (unsaved) {
            event.preventDefault();
            setAsking(true);
          }
        }}
      >
        ← {t("back")}
      </Link>
      {asking ? (
        <NeonConfirmDialog
          title={t("title")}
          body={t("body")}
          confirmLabel={t("confirm")}
          cancelLabel={t("stay")}
          errorFallback={t("body")}
          onConfirm={() => {
            router.push(href);
            return Promise.resolve();
          }}
          onClose={() => setAsking(false)}
        />
      ) : null}
    </>
  );
}
