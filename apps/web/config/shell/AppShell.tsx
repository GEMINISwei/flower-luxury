"use client"

import Image from "next/image"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { Fragment, useTransition } from "react"
import { ChevronsUpDown, House, LayoutDashboard, LogOut, Settings, UserRound, type LucideIcon } from "lucide-react"
import { ICON_SIZE, Menu, type MenuItem } from "@/shared/ui"
import { useLocale, useT } from "@/shared/i18n/context"
import { usePublicConfig } from "@/shared/runtime/context"
import { appMessages } from "@/config/i18n"
import { logout } from "@/config/session-actions"
import type { ProtectedRoute, RouteArea } from "@/shared/module"
import { type AccountMenuEntry, type AccountMenuLabel, getAccountMenuEntries } from "./account-menu"
import MobileNavigation from "./MobileNavigation"
import { NAV_ICONS } from "./nav-icons"
import { getShellRoutes, isShellLinkActive } from "./navigation"
import styles from "./shell.module.css"

type NavLinkProps = {
  href: string
  icon: React.ReactNode
  label: string
}

function NavLink({ href, icon, label }: NavLinkProps) {
  const pathname = usePathname()
  const isActive = isShellLinkActive(pathname, href)

  return (
    <Link
      href={href}
      className={`${styles.navLink} ${isActive ? styles.navLinkActive : ""}`}
      title={label}
      prefetch={false}
      aria-current={isActive ? "page" : undefined}
    >
      {icon}
      <span className={styles.navLinkLabel}>{label}</span>
    </Link>
  )
}

type AppShellProps = {
  area: RouteArea
  nickname: string
  userRole: string
  permissions: readonly string[]
  children: React.ReactNode
}

// `Record<AccountMenuLabel, …>` 是窮盡的: 選單多一種項目卻沒給圖示會編譯失敗。
const ENTRY_ICONS: Record<AccountMenuLabel, LucideIcon> = {
  goAdminArea: LayoutDashboard,
  goUserArea: House,
  accountSettings: UserRound,
  systemSettings: Settings,
  logout: LogOut,
}

/** 帳號操作: 側欄的頭像選單與手機的「更多」共用同一份項目。 */
function useAccountMenuItems(area: RouteArea, permissions: readonly string[]): MenuItem[] {
  const t = useT(appMessages)
  const router = useRouter()
  const [, startTransition] = useTransition()

  function toItem(entry: AccountMenuEntry): MenuItem {
    const Icon = ENTRY_ICONS[entry.label]
    return {
      icon: <Icon size={ICON_SIZE.sm} />,
      label: t(entry.label),
      onClick: entry.kind === "logout"
        ? () => startTransition(() => logout())
        : () => router.push(entry.href),
    }
  }

  return getAccountMenuEntries(area, permissions).map(toItem)
}

export default function AppShell({
  area, nickname, userRole, permissions, children,
}: AppShellProps) {
  const t = useT(appMessages)
  const locale = useLocale()
  const { systemName } = usePublicConfig()
  const avatarText = nickname[0]?.toUpperCase() ?? "?"
  const visibleRoutes = getShellRoutes(area, permissions)
  const accountItems = useAccountMenuItems(area, permissions)
  const avatar = <span className={styles.userAvatar} aria-hidden>{avatarText}</span>

  // 側欄依 manifest 宣告的分組顯示, 沒有分組的排在預設標題底下; 順序跟著路由的宣告順序。
  const defaultSection = t(area === "admin" ? "navSectionAdmin" : "navSection")
  const sectionOf = (route: Pick<ProtectedRoute, "section">) =>
    route.section?.[locale] ?? defaultSection
  const sections = [...new Set(visibleRoutes.map(sectionOf))]

  return (
    <div className={styles.shell}>
      <aside className={styles.sidebar}>
        <div className={styles.sidebarLogo}>
          <Link href="/" className={styles.brand} aria-label={systemName} prefetch={false}>
            <Image src="/logo.png" alt="" width={150} height={150} className={styles.emblem} />
            <span className={styles.sidebarWordmark}>{systemName}</span>
          </Link>
          {/* 切換區域收進頭像選單之後, 這是唯一一眼看得出「現在在後台」的地方。 */}
          {area === "admin" && <span className={styles.areaBadge}>{t("adminAreaBadge")}</span>}
        </div>

        <nav className={styles.sidebarNav} aria-label={t("mainNav")}>
          {/* 一般帳號目前沒有任何導覽項目 (設定在頭像選單裡), 不要留一個底下空空的標題。 */}
          {sections.map((section) => (
            <Fragment key={section}>
              <span className={styles.navSectionLabel}>{section}</span>
              {visibleRoutes.filter((route) => sectionOf(route) === section).map((route) => {
                const Icon = NAV_ICONS[route.navIcon]
                return (
                  <NavLink
                    key={route.path}
                    href={route.path}
                    icon={<Icon size={ICON_SIZE.sm} aria-hidden />}
                    label={route.label[locale]}
                  />
                )
              })}
            </Fragment>
          ))}
        </nav>

        {nickname && (
          <div className={styles.sidebarFooter}>
            <Menu
              placement="above"
              fullWidth
              triggerLabel={t("accountMenu")}
              triggerClassName={styles.sidebarUser}
              items={accountItems}
              trigger={
                <>
                  {avatar}
                  <span className={styles.userDetails}>
                    <span className={styles.userName}>{nickname}</span>
                    <span className={styles.userRole}>{userRole}</span>
                  </span>
                  <ChevronsUpDown size={ICON_SIZE.sm} className={styles.userMenuIcon} aria-hidden />
                </>
              }
            />
          </div>
        )}
      </aside>

      <MobileNavigation
        area={area}
        permissions={permissions}
        nickname={nickname}
        userRole={userRole}
        accountItems={accountItems}
      />

      {children}
    </div>
  )
}
