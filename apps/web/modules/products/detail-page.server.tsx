import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { getBrandOptions } from "@/modules/brands/public.server"
import { hasPermission } from "@/shared/access/permissions"
import { api, call } from "@/shared/api/client.server"
import { getT } from "@/shared/i18n/locale.server"
import { Container, ErrorState } from "@/shared/ui"
import { productMessages } from "./i18n"
import { getProduct } from "./product.server"
import ProductDetail from "./ui/ProductDetail"

export type ProductDetailPageProps = { params: Promise<{ id: string }> }

export async function generateMetadata() {
  return { title: (await getT(productMessages))("detail") }
}

export default async function ProductDetailPage({ params }: ProductDetailPageProps) {
  const { id } = await params
  const user = await requirePermission("products:read")
  const [product, photos, brands, t] = await Promise.all([
    getProduct(id),
    call(api.GET("/api/products/{product_id}/photos", { params: { path: { product_id: id } } })),
    getBrandOptions(),
    getT(productMessages),
  ])
  if (!product.ok || !photos.ok || !brands.ok) {
    return <Container padded><ErrorState>{t("failed")}</ErrorState></Container>
  }

  return (
    <ProductDetail
      product={product.data}
      photos={photos.data.items}
      brands={brands.data.items}
      canWrite={hasPermission(user?.permissions ?? [], "products:write")}
    />
  )
}
