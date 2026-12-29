import "server-only"
export { default as ProductsPage, generateMetadata as generateProductsMetadata } from "./page.server"
export type { ProductsPageProps } from "./page.server"
export { default as NewProductPage,
  generateMetadata as generateNewProductMetadata } from "./new-page.server"
export { default as ProductDetailPage,
  generateMetadata as generateProductDetailMetadata } from "./detail-page.server"
export type { ProductDetailPageProps } from "./detail-page.server"
export { default as ProductHistoryPage,
  generateMetadata as generateProductHistoryMetadata } from "./history-page.server"
export type { ProductHistoryPageProps } from "./history-page.server"
export { getPhotoFile, getPhotoOriginal } from "./photo-file.server"
