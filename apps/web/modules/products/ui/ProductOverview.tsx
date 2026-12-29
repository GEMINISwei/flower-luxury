"use client"

import Image from "next/image"
import { ImagePlus, Images } from "lucide-react"
import { ICON_SIZE, StatusBadge } from "@/shared/ui"
import { useT } from "@/shared/i18n/context"
import type { PhotoInfo, ProductInfo } from "../types"
import { productCapabilities } from "../capabilities"
import { CATEGORIES } from "../constants"
import { productMessages } from "../i18n"
import { galleryPhotos, photoUrl } from "../photos"
import styles from "./product-detail.module.css"

export default function ProductOverview({ product, photos, canWrite, onPhotos }: {
  product: ProductInfo; photos: PhotoInfo[]; canWrite: boolean; onPhotos: () => void
}) {
  const t = useT(productMessages)
  const [main] = galleryPhotos(photos)
  const caps = productCapabilities(product.status, canWrite)
  const emptyLabel = caps.canEdit ? t("addPhotos") : t("noPhotos")
  return <div className={styles.hero}>
    <button type="button" className={styles.mainPhotoTrigger} onClick={onPhotos}
      aria-label={main ? t("openPhotos") : emptyLabel}>
      {main ? <>
        <Image unoptimized width={160} height={160} src={photoUrl(main.id, "320")}
          alt={product.name} className={styles.mainImage} />
        <span className={styles.photoCount}><Images size={ICON_SIZE.sm} aria-hidden />
          {t("photoCount", { count: photos.length })}</span>
      </> : <span className={styles.photoPlaceholder}>
        <ImagePlus size={ICON_SIZE.lg} aria-hidden /><span>{emptyLabel}</span>
      </span>}
    </button>
    <div className={styles.identity}>
      <div className={styles.meta}><StatusBadge label={t(product.status)}
        variant={product.status === "sold" ? "success" : "warning"} />
        <StatusBadge label={t(CATEGORIES[product.category])} variant="info" />
        <span>{product.sku}</span></div>
      <h2 className={styles.title}>{product.name}</h2>
      <p className={styles.brand}>{product.brand}</p>
    </div>
    <p className={styles.price} aria-label={t("cost_price")}>
      NT$ {product.cost_price.toLocaleString()}
    </p>
  </div>
}
