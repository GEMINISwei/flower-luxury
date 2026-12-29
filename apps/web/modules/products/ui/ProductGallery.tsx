"use client"

import Image from "next/image"
import { ImageOff, Check, Trash2, Download } from "lucide-react"
import { Button, ICON_SIZE, StatusBadge } from "@/shared/ui"
import { useT } from "@/shared/i18n/context"
import type { PhotoInfo, ProductStatus } from "../types"
import { photoCapabilities } from "../capabilities"
import { galleryPhotos, originalPhotoUrl, photoUrl } from "../photos"
import { productMessages } from "../i18n"
import styles from "./product-detail.module.css"

export default function ProductGallery({
  photos, name, status, canWrite, isPending, onSetMain, onDelete,
}: {
  photos: PhotoInfo[]; name: string; status: ProductStatus; canWrite: boolean; isPending: boolean
  onSetMain: (id: string) => void; onDelete: (id: string) => void
}) {
  const t = useT(productMessages)
  const gallery = galleryPhotos(photos)
  return <section className={styles.imagePanel} aria-label={t("photos")}>
    {!gallery.length && <div className={styles.placeholder}>
      <ImageOff size={ICON_SIZE.lg} aria-hidden /><span>{t("noPhotos")}</span>
    </div>}
    {gallery.map((photo, index) => {
      const isMain = index === 0
      const caps = photoCapabilities(status, canWrite, isMain)
      return <figure key={photo.id} className={styles.imageCard} data-main={isMain}>
        <a className={styles.imageFrame} href={photoUrl(photo.id)} target="_blank" rel="noreferrer">
          <Image unoptimized width={640} height={640} src={photoUrl(photo.id, "640")}
            alt={`${name} · ${t("photoPreview")} ${index + 1}`} className={styles.mainImage} />
          {isMain && <span className={styles.mainBadge}>
            <StatusBadge label={t("main")} variant="warning" /></span>}
        </a>
        <figcaption className={styles.photoActions}>
          {photo.has_original ? <a className={styles.downloadPhoto}
            href={originalPhotoUrl(photo.id)} download><Download size={ICON_SIZE.sm} aria-hidden />{t("downloadOriginal")}</a>
            : <span className={styles.originalUnavailable}>{t("originalUnavailable")}</span>}
          {caps.canSetMain && <Button variant="outlined" disabled={isPending}
            icon={<Check size={ICON_SIZE.sm} aria-hidden />}
            onClick={() => onSetMain(photo.id)}>
            {t("setMain")}</Button>}
          {caps.canDelete && <Button variant="outlined" disabled={isPending}
            className={styles.deletePhotoButton} icon={<Trash2 size={ICON_SIZE.sm} aria-hidden />}
            onClick={() => onDelete(photo.id)}>{t("delete")}</Button>}
        </figcaption>
      </figure>
    })}
  </section>
}
