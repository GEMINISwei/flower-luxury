import type { PhotoInfo, PhotoSize } from "./types"

const PHOTOS_PATH = "/products/photos"

/** 照片的網址由 app/ 底下的 route handler 接手, 要登入才讀得到。沒給尺寸時是瀏覽用的大圖。 */
export function photoUrl(id: string, size?: Exclude<PhotoSize, "full">): string {
  return `${PHOTOS_PATH}/${id}/file${size ? `?size=${size}` : ""}`
}

export function originalPhotoUrl(id: string): string {
  return `${PHOTOS_PATH}/${id}/download`
}

/** 主圖在前, 其餘照上傳順序。 */
export function galleryPhotos(photos: readonly PhotoInfo[]): PhotoInfo[] {
  return [...photos].sort((left, right) =>
    Number(right.is_main) - Number(left.is_main) || left.sort_order - right.sort_order)
}

export function photoFormData(files: readonly File[]): FormData {
  const body = new FormData()
  files.forEach((file) => body.append("files", file))
  return body
}
