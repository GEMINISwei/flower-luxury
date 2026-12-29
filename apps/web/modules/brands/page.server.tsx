import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { hasPermission } from "@/shared/access/permissions"
import { api, call } from "@/shared/api/client.server"
import { errorMessage } from "@/shared/api/result"
import { getT } from "@/shared/i18n/locale.server"
import { brandMessages } from "./i18n"
import BrandsView from "./ui/BrandsView"

/** 全部品牌, 含停用的: 已經引用停用品牌的資料要看得到它。 */
export async function getBrandOptions() {
  return call(api.GET("/api/brands", { params: { query: { include_inactive: true } } }))
}

export async function generateMetadata() {
  return { title: (await getT(brandMessages))("title") }
}

export default async function BrandsPage() {
  const t = await getT(brandMessages)
  const user = await requirePermission("brands:read")
  const result = await getBrandOptions()

  return (
    <BrandsView
      brands={result.ok ? result.data.items : []}
      errorMessage={errorMessage(result, t("failed"))}
      canWrite={hasPermission(user?.permissions ?? [], "brands:write")}
    />
  )
}
