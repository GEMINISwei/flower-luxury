import type { paths } from "@/shared/api/schema"
import type { Schema } from "@/shared/api/types"

export type ProductInfo = Schema<"ProductInfo">
export type ProductForm = Schema<"ProductForm">
export type ProductStatus = ProductInfo["status"]
export type ProductCategory = ProductInfo["category"]
export type StatusHistoryInfo = Schema<"StatusHistoryInfo">
export type ProductQuery = NonNullable<paths["/api/products"]["get"]["parameters"]["query"]>
export type SuggestionField =
  paths["/api/products/suggestions"]["get"]["parameters"]["query"]["field"]
