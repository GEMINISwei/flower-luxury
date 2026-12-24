import { getCurrentUser } from "@/modules/auth/public.server"
import { getLocale } from "@/shared/i18n/locale.server"
import type { RouteArea } from "@/shared/module"
import AppShell from "./AppShell"
import { accountRoleLabel } from "./role-label"
import styles from "./shell.module.css"

type AreaLayoutProps = {
  area: RouteArea
  children: React.ReactNode
}

/** 兩區共用的外殼。`<main>` 由這裡提供, 頁面與模組不自己渲染。 */
export default async function AreaLayout({ area, children }: AreaLayoutProps) {
  const [user, locale] = await Promise.all([getCurrentUser(), getLocale()])

  return (
    <AppShell
      area={area}
      nickname={user?.nickname ?? ""}
      userRole={accountRoleLabel(user?.roles ?? [], locale)}
      permissions={user?.permissions ?? []}
    >
      <main className={styles.main}>{children}</main>
    </AppShell>
  )
}
