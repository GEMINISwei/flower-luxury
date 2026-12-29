import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { api, call } from "@/shared/api/client.server"
import { getT } from "@/shared/i18n/locale.server"
import { Container, ErrorState, FormPageShell } from "@/shared/ui"
import { productMessages } from "./i18n"
import { PRODUCTS_PATH } from "./manifest"
import { getProduct } from "./product.server"
import styles from "./ui/product-detail.module.css"
import StatusTimeline from "./ui/StatusTimeline"

export type ProductHistoryPageProps = { params: Promise<{ id: string }> }

export async function generateMetadata() {
  return { title: (await getT(productMessages))("productHistory") }
}

export default async function ProductHistoryPage({ params }: ProductHistoryPageProps) {
  const { id } = await params
  await requirePermission("products:read")
  const [product, history, t] = await Promise.all([
    getProduct(id),
    call(api.GET("/api/products/{product_id}/history", { params: { path: { product_id: id } } })),
    getT(productMessages),
  ])
  if (!product.ok || !history.ok) {
    return <Container padded><ErrorState>{t("failed")}</ErrorState></Container>
  }

  return (
    <FormPageShell
      title={t("productHistory")}
      backHref={`${PRODUCTS_PATH}/${id}`}
      backLabel={t("backToDetail")}
    >
      <div className={styles.stack}>
        <div><h2>{product.data.name}</h2><p>{product.data.sku}</p></div>
        <StatusTimeline histories={history.data.items} createdAt={product.data.created_at} />
      </div>
    </FormPageShell>
  )
}
