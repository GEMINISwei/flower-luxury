"use client"

import { useEffect, useRef, useState } from "react"
import Image from "next/image"
import { Button } from "@/shared/ui"
import { useT } from "@/shared/i18n/context"
import { productMessages } from "../i18n"
import PhotoPicker from "./PhotoPicker"
import styles from "./photo-picker.module.css"

// 選好的檔案還沒有網址, 掛載後才換成瀏覽器產生的暫時網址; 在那之前是一個透明的點。
const PENDING = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="

export default function NewProductPhotos({ files, disabled, error, onSelect, onRemove }: {
  files: File[]; disabled: boolean; error: string
  onSelect: (files: File[]) => void; onRemove: (index: number) => void
}) {
  const t = useT(productMessages)
  return <section className={styles.section}>
    <h3>{t("photos")}</h3>
    <PhotoPicker disabled={disabled} onSelect={onSelect} />
    <p className={styles.hint}>{t("newPhotosHint")}</p>
    {error && <p className={styles.error} role="alert">{error}</p>}
    <div className={styles.previews}>
      {files.map((file, index) => <figure className={styles.photo} key={index}>
        <PhotoPreview file={file} />
        <figcaption>{file.name}</figcaption>
        <Button variant="outlined" disabled={disabled} onClick={() => onRemove(index)}>
          {t("removePhoto")}</Button>
      </figure>)}
    </div>
  </section>
}

function PhotoPreview({ file }: { file: File }) {
  const t = useT(productMessages)
  const image = useRef<HTMLImageElement>(null)
  const [failedFile, setFailedFile] = useState<File | null>(null)
  useEffect(() => {
    const url = URL.createObjectURL(file)
    if (image.current) image.current.src = url
    return () => URL.revokeObjectURL(url)
  }, [file])
  if (failedFile === file) {
    return <div className={styles.previewFallback}>{t("previewUnavailable")}</div>
  }
  return <Image ref={image} unoptimized width={160} height={160} src={PENDING}
    className={styles.preview} alt={file.name} onError={() => setFailedFile(file)} />
}
