import { getRoleDisplayName, rolesMessages } from "@/modules/roles/public.client"
import type { Schema } from "@/shared/api/types"
import { translate } from "@/shared/i18n/dictionary"
import type { Locale } from "@/shared/i18n/locale"
import { appMessages } from "@/config/i18n"

/** 外殼上顯示的身分: 目前有效的角色名稱。停用的角色不給任何權限, 所以不列。 */
export function accountRoleLabel(roles: readonly Schema<"RoleRef">[], locale: Locale) {
  const t = translate(appMessages, locale)
  const roleT = translate(rolesMessages, locale)
  const names = roles
    .filter((role) => !role.is_disabled)
    .map((role) => getRoleDisplayName(role, roleT))
  return names.length > 0 ? names.join(t("roleSeparator")) : t("roleUnassigned")
}
