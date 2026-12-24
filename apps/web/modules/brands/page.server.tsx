import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { hasPermission } from "@/shared/access/permissions"
import { api, call } from "@/shared/api/client.server"
import { errorMessage } from "@/shared/api/result"
import { getT } from "@/shared/i18n/locale.server"
import { brandMessages } from "./i18n"
import BrandsView from "./ui/BrandsView"

export async function generateMetadata() {
  return { title: (await getT(brandMessages))("title") }
}

export default async function BrandsPage() {
  const t = await getT(brandMessages)
  const user = await requirePermission("brands:read")
  const result = await call(
    api.GET("/api/brands", { params: { query: { include_inactive: true } } }),
  )

  return (
    <BrandsView
      brands={result.ok ? result.data.items : []}
      errorMessage={errorMessage(result, t("failed"))}
      canWrite={hasPermission(user?.permissions ?? [], "brands:write")}
    />
  )
}
