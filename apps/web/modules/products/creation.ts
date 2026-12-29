import type { ApiResult } from "@/shared/api/types"
import { photoFormData } from "./photos"

export async function saveProductWithPhotos({ productId, files, save, upload, onCreated }: {
  productId: string | null
  files: readonly File[]
  save: () => Promise<ApiResult<{ id: string }>>
  upload: (id: string, body: FormData) => Promise<ApiResult<unknown>>
  onCreated: (id: string) => void
}): Promise<ApiResult<{ id: string }>> {
  let id = productId
  if (!id) {
    const created = await save()
    if (!created.ok) return created
    id = created.data.id
    // 先記住編號, 上傳失敗或連線中斷後仍可補傳到同一個商品。
    onCreated(id)
  }
  if (files.length) {
    const uploaded = await upload(id, photoFormData(files))
    if (!uploaded.ok) return uploaded
  }
  return { ok: true, data: { id } }
}
