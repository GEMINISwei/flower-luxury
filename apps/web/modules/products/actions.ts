"use server"

import { revalidatePath } from "next/cache"
import { redirect } from "next/navigation"
import { api, call } from "@/shared/api/client.server"
import { getLocale, getT } from "@/shared/i18n/locale.server"
import { pageFrom } from "@/shared/pagination/query"
import { productListQuery } from "./capabilities"
import { PRODUCTS_PAGE_LIMIT } from "./constants"
import { productMessages } from "./i18n"
import { PRODUCTS_PATH } from "./manifest"
import { photoFormData } from "./photos"
import type { ProductForm, ProductQuery, SuggestionField } from "./types"
import { validatePhotoBatch } from "./validation"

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

export async function uploadPhotos(id: string, data: FormData) {
  const files = data.getAll("files").filter((file) => file instanceof File)
  const message = validatePhotoBatch(files, await getLocale())
  if (message) {
    const error = { status: 422, code: "photo_batch", message, requestId: "", fields: {} }
    return { ok: false as const, error }
  }
  const upload = api.POST("/api/products/{product_id}/photos", {
    params: { path: { product_id: id } },
    // 契約裡的檔案是字串; 實際送出的是 multipart, boundary 由 fetch 產生。
    body: { files: [] }, bodySerializer: () => photoFormData(files),
  })
  return call(upload, refresh)
}

export async function setMainPhoto(id: string, photoId: string) {
  return call(
    api.PUT("/api/products/{product_id}/photos/main", {
      params: { path: { product_id: id } }, body: { photo_id: photoId },
    }),
    refresh,
  )
}

export async function deletePhoto(id: string, photoId: string) {
  return call(
    api.DELETE("/api/products/{product_id}/photos/{photo_id}", {
      params: { path: { product_id: id, photo_id: photoId } },
    }),
    refresh,
  )
}
