"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { History, Pencil, Trash2 } from "lucide-react"
import { FormPageShell, ICON_SIZE, Modal, Surface } from "@/shared/ui"
import { useT } from "@/shared/i18n/context"
import { formatDateTime } from "@/shared/i18n/date-time"
import type { BrandInfo } from "@/modules/brands/public.client"
import type { PhotoInfo, ProductInfo } from "../types"
import { productMessages } from "../i18n"
import { productCapabilities } from "../capabilities"
import ProductForm from "./ProductForm"
import ProductOverview from "./ProductOverview"
import PhotoPanel from "./PhotoPanel"
import DeleteProductDialog from "./DeleteProductDialog"
import { useProductReturnHref } from "./useProductListState"
import styles from "./product-detail.module.css"

export default function ProductDetail({
  product, photos, brands, canWrite,
}: {
  product: ProductInfo; photos: PhotoInfo[]; brands: BrandInfo[]; canWrite: boolean
}) {
  const t = useT(productMessages)
  const router = useRouter()
  const backHref = useProductReturnHref(product.id)
  const [action, setAction] = useState<"edit" | "delete" | "photos" | null>(null)
  const caps = productCapabilities(product.status, canWrite)
  const basic = [
    [t("model_name"), product.model_name], [t("serial_number"), product.serial_number],
    [t("year"), product.year], [t("color"), product.color],
    [t("created"), formatDateTime(product.created_at, "Asia/Taipei").slice(0, 10)],
    [t("updated"), product.updated_at
      ? formatDateTime(product.updated_at, "Asia/Taipei").slice(0, 10) : null],
  ]
  return <FormPageShell title={t("detail")} subtitle={product.sku}
    backHref={backHref} backLabel={t("back")} actions={[
      caps.canEdit && { label: t("edit"), icon: <Pencil size={ICON_SIZE.md} />,
        primary: true, onClick: () => setAction("edit") },
      caps.canDelete && { label: t("deleteProduct"), icon: <Trash2 size={ICON_SIZE.md} />,
        color: "error", onClick: () => setAction("delete") },
      { label: t("viewHistory"), icon: <History size={ICON_SIZE.md} />,
        onClick: () => router.push(`/products/${product.id}/history`) },
    ]}>
    <div className={styles.stack}>
      <section className={styles.summary}>
        <ProductOverview product={product} photos={photos} canWrite={canWrite}
          onPhotos={() => setAction("photos")} />
        <Surface className={styles.infoCard}>
          <h3>{t("basicInfo")}</h3>
          <dl className={styles.details}>
            {basic.map(([label, value]) => <div key={String(label)}>
              <dt>{label}</dt><dd>{String(value ?? "").trim() || "-"}</dd>
            </div>)}
            <div className={styles.notes}>
              <dt>{t("internal_note")}</dt><dd>{product.internal_note?.trim() || "-"}</dd>
            </div>
          </dl>
        </Surface>
      </section>
    </div>
    {action === "photos" && <PhotoPanel id={product.id} name={product.name} photos={photos}
      status={product.status} canWrite={canWrite} onClose={() => setAction(null)} />}
    {action === "edit" && caps.canEdit && <Modal title={t("edit")} open
      onOpenChange={(open) => { if (!open) setAction(null) }}>
      <ProductForm key={product.id} product={product} brands={brands}
        onSaved={() => setAction(null)} />
    </Modal>}
    {action === "delete" && caps.canDelete && <DeleteProductDialog id={product.id}
      name={product.name} onClose={() => setAction(null)} />}
  </FormPageShell>
}
