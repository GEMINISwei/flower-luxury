import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { hasPermission } from "@/shared/access/permissions"
import { api, call } from "@/shared/api/client.server"
import { errorMessage } from "@/shared/api/result"
import { getT } from "@/shared/i18n/locale.server"
import { vendorMessages } from "./i18n"
import VendorsView from "./ui/VendorsView"

export async function generateMetadata() {
  return { title: (await getT(vendorMessages))("title") }
}

export default async function VendorsPage() {
  const t = await getT(vendorMessages)
  const user = await requirePermission("vendors:read")
  const result = await call(
    api.GET("/api/vendors", { params: { query: { include_inactive: true } } }),
  )

  return (
    <VendorsView
      vendors={result.ok ? result.data.items : []}
      errorMessage={errorMessage(result, t("failed"))}
      canWrite={hasPermission(user?.permissions ?? [], "vendors:write")}
    />
  )
}
