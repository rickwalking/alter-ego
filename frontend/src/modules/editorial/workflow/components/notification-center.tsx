"use client";
import { NeonBadge } from "@/components/atoms/neon-badge";
import { NeonButton } from "@/components/atoms/neon-button";

import { useState } from "react";
import { useLocale, useTranslations } from "next-intl";
import { Bell } from "lucide-react";
import { formatLocaleDateTime } from "@/lib/locale-format";
import { useNotifications } from "@/modules/editorial/workflow/hooks/use-notifications";
import type { NotificationTextProps } from "./types";

const LINKEDIN_NOT_POSTED = "linkedin_not_posted";

/** The notices this page knows are said in its language, the others as sent. */
function NotificationText({
  item,
}: Readonly<NotificationTextProps>): React.ReactElement {
  const t = useTranslations("workflow.notifications");
  const known = item.notification_type === LINKEDIN_NOT_POSTED;
  const body = known ? t("linkedinBody") : item.body;
  return (
    <>
      <p className="text-sm font-medium">
        {known ? t("linkedinTitle") : item.title}
      </p>
      {body && (
        <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
          {body}
        </p>
      )}
    </>
  );
}

export function NotificationCenter() {
  const t = useTranslations("workflow.notifications");
  const locale = useLocale();
  const { notifications, unreadCount, loading, error, markRead } =
    useNotifications();
  const [open, setOpen] = useState(false);

  return (
    <div className="relative">
      <NeonButton
        variant="ghost"
        size="icon"
        className="relative"
        aria-label={t("ariaLabel")}
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      >
        <Bell className="h-5 w-5" />
        {unreadCount > 0 && (
          <NeonBadge className="absolute -top-1 -right-1 h-5 min-w-5 px-1 text-xs">
            {unreadCount}
          </NeonBadge>
        )}
      </NeonButton>
      {open && (
        <div className="absolute right-0 top-full mt-2 w-80 rounded-md border bg-background shadow-lg z-50">
          <div className="border-b px-4 py-3 font-medium text-sm">
            {t("title")}
          </div>
          <div className="max-h-80 overflow-y-auto">
            {error && (
              <p role="alert" className="p-4 text-sm text-destructive">
                {error}
              </p>
            )}
            {loading && (
              <p className="p-4 text-sm text-muted-foreground">
                {t("loading")}
              </p>
            )}
            {!loading && notifications.length === 0 && (
              <p className="p-4 text-sm text-muted-foreground">{t("empty")}</p>
            )}
            {notifications.map((item) => (
              <button
                key={item.id}
                type="button"
                className="w-full text-left px-4 py-3 border-b hover:bg-muted/50 transition-colors"
                onClick={() => void markRead(item.id)}
              >
                <NotificationText item={item} />
                <p className="text-xs text-muted-foreground mt-1">
                  {formatLocaleDateTime(item.created_at, locale)}
                </p>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
