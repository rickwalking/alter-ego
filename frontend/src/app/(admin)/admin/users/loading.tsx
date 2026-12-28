import { useTranslations } from "next-intl";
import { UsersSkeleton } from "@/components/admin/users-skeleton";

export default function UsersLoading(): React.ReactElement {
  const t = useTranslations("admin");
  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-text-primary">
        {t("usersTitle")}
      </h1>
      <UsersSkeleton />
    </div>
  );
}
