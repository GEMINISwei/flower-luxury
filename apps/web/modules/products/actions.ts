"use server"

import { revalidatePath } from "next/cache"
import { redirect } from "next/navigation"
import { api, call } from "@/shared/api/client.server"
import { getT } from "@/shared/i18n/locale.server"
import { pageFrom } from "@/shared/pagination/query"
import { productListQuery } from "./capabilities"
import { PRODUCTS_PAGE_LIMIT } from "./constants"
import { productMessages } from "./i18n"
import { PRODUCTS_PATH } from "./manifest"
import type { ProductForm, ProductQuery, SuggestionField } from "./types"

const refresh = { revalidate: PRODUCTS_PATH }

/** 手機捲到底部時續載下一批。 */
export async function loadProductPage(filters: Record<string, string>, cursor: string) {
  const t = await getT(productMessages)
  const query: ProductQuery = {
    ...productListQuery(filters), cursor, direction: "next", limit: PRODUCTS_PAGE_LIMIT,
  }
  return pageFrom(await call(api.GET("/api/products", { params: { query } })), t("failed"))
}

// 建議只是輔助輸入, 查不到時讓使用者照常打字, 不顯示錯誤。
export async function loadFieldSuggestions(field: SuggestionField, keyword: string) {
  const result = await call(
    api.GET("/api/products/suggestions", { params: { query: { field, q: keyword } } }),
  )
  return result.ok ? result.data.values : []
}

export async function createProduct(data: ProductForm) {
  return call(api.POST("/api/products", { body: data }), refresh)
}

export async function updateProduct(id: string, data: ProductForm) {
  const result = await call(
    api.PUT("/api/products/{product_id}", { params: { path: { product_id: id } }, body: data }),
    refresh,
  )
  if (result.ok) revalidatePath(`${PRODUCTS_PATH}/${id}`, "layout")
  return result
}

export async function deleteProduct(id: string) {
  const result = await call(
    api.DELETE("/api/products/{product_id}", { params: { path: { product_id: id } } }),
    refresh,
  )
  // 刪除後不再算繪目前的詳情頁, 直接由 Server Action 導向列表。
  if (result.ok) redirect(PRODUCTS_PATH)
  return result
}
