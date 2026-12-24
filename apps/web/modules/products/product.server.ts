import "server-only"
import { notFound } from "next/navigation"
import { api, call } from "@/shared/api/client.server"

/** 詳情與歷程頁共用: 商品不存在、已刪除或網址不是商品 id 時顯示找不到頁面。 */
export async function getProduct(id: string) {
  const result = await call(
    api.GET("/api/products/{product_id}", { params: { path: { product_id: id } } }),
  )
  if (!result.ok && [404, 422].includes(result.error.status)) notFound()
  return result
}
