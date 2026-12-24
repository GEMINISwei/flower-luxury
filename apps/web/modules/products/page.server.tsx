import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { getBrandOptions } from "@/modules/brands/public.server"
import { hasPermission } from "@/shared/access/permissions"
import { api, call } from "@/shared/api/client.server"
import { getT } from "@/shared/i18n/locale.server"
import { pageFrom, pageQuery, parsePagination } from "@/shared/pagination/query"
import { productListQuery } from "./capabilities"
import { PRODUCTS_PAGE_LIMIT } from "./constants"
import { productMessages } from "./i18n"
import type { ProductQuery } from "./types"
import ProductsView from "./ui/ProductsView"

export type ProductsPageProps = { searchParams?: Promise<Record<string, string>> }

export async function generateMetadata() {
  return { title: (await getT(productMessages))("title") }
}

export default async function ProductsPage({ searchParams }: ProductsPageProps) {
  const t = await getT(productMessages)
  const user = await requirePermission("products:read")
  const params = await searchParams
  const pagination = parsePagination(params)
  const fields = ["keyword", "brand_id", "category", "status", "color", "year"]
  const filters = Object.fromEntries(fields.map((key) => [key, params?.[key] ?? ""]))
  const query: ProductQuery = {
    ...productListQuery(filters), ...pageQuery(pagination, PRODUCTS_PAGE_LIMIT),
  }
  const [result, brands] = await Promise.all([
    call(api.GET("/api/products", { params: { query } })),
    getBrandOptions(),
  ])
  const { items, meta, errorMessage } = pageFrom(result, t("failed"))

  return (
    <ProductsView
      // 篩選、分頁或重新整理後重建列表, 避免續載中的舊請求混進新的結果。
      key={JSON.stringify([params, items, meta])}
      products={items}
      filters={filters}
      meta={meta}
      seq={pagination.seq}
      brands={brands.ok ? brands.data.items : []}
      errorMessage={errorMessage || (brands.ok ? "" : t("failed"))}
      canWrite={hasPermission(user?.permissions ?? [], "products:write")}
    />
  )
}
