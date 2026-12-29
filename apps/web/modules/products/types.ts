import type { paths } from "@/shared/api/schema"
import type { Schema } from "@/shared/api/types"

export type ProductInfo = Schema<"ProductInfo">
export type ProductForm = Schema<"ProductForm">
export type ProductStatus = ProductInfo["status"]
export type ProductCategory = ProductInfo["category"]
export type PhotoInfo = Schema<"PhotoInfo">
export type PhotoSize = NonNullable<NonNullable<
  paths["/api/products/photos/{photo_id}/file"]["get"]["parameters"]["query"]>["size"]>
export type StatusHistoryInfo = Schema<"StatusHistoryInfo">
export type ProductQuery = NonNullable<paths["/api/products"]["get"]["parameters"]["query"]>
export type SuggestionField =
  paths["/api/products/suggestions"]["get"]["parameters"]["query"]["field"]
