import { expect, it } from "vitest"
import { photoCapabilities, productFormCapabilities, selectProductPhotos }
  from "@/modules/products/capabilities"
import { galleryPhotos, originalPhotoUrl, photoUrl } from "@/modules/products/photos"
import type { PhotoInfo } from "@/modules/products/types"

const photos: PhotoInfo[] = [
  { id: "side", is_main: false, sort_order: 2, has_original: true },
  { id: "main", is_main: true, sort_order: 3, has_original: true },
  { id: "back", is_main: false, sort_order: 1, has_original: false },
]
const file = (name: string, size = 100) => ({ name, size })

it("圖庫把主圖放在最前面，其餘照上傳順序，且不更動原清單", () => {
  expect(galleryPhotos(photos).map((photo) => photo.id)).toEqual(["main", "back", "side"])
  expect(photos[0].id).toBe("side")
  expect(galleryPhotos([])).toEqual([])
})

it("照片網址不經過 /api/，沒指定尺寸時是大圖", () => {
  expect(photoUrl("a")).toBe("/products/photos/a/file")
  expect(photoUrl("a", "128")).toBe("/products/photos/a/file?size=128")
  expect(originalPhotoUrl("a")).toBe("/products/photos/a/download")
})

it("只有未收購商品的其他照片，而且有修改權限，才能設主圖及刪除", () => {
  const locked = { canSetMain: false, canDelete: false }
  expect(photoCapabilities("not_acquired", true, false)).toEqual({
    canSetMain: true, canDelete: true,
  })
  expect(photoCapabilities("not_acquired", true, true)).toEqual(locked)
  expect(photoCapabilities("not_acquired", false, false)).toEqual(locked)
  expect(photoCapabilities("sold", true, false)).toEqual(locked)
})

it("選檔與連續拍照依加入順序累加且不更動原清單", () => {
  const current = [file("first.jpg")]
  const incoming = [file("camera.jpg"), file("another.HEIC")]
  expect(selectProductPhotos(current, incoming, "zh")).toEqual({ files: [...current, ...incoming] })
  expect(current).toHaveLength(1)
})

it("取消相機或選檔保留原有照片", () => {
  const current = [file("first.jpg")]
  expect(selectProductPhotos(current, [], "en")).toEqual({ files: current })
})

it("累加超過 15 MiB、空檔案或格式不支援時保留原清單並提供中英錯誤", () => {
  const current = [file("first.jpg", 8 * 1024 * 1024)]
  for (const incoming of [file("second.jpg", 8 * 1024 * 1024), file("empty.jpg", 0)]) {
    expect(selectProductPhotos(current, [incoming], "zh")).toEqual({
      files: current, error: "請選擇照片，單次合計不得超過 15 MiB，且檔案不可為空",
    })
  }
  expect(selectProductPhotos(current, [file("bad.svg")], "en")).toEqual({
    files: current, error: "Only JPEG, PNG, WebP and HEIC photos are supported",
  })
})

it("建立後照片失敗時鎖定已存欄位並允許補傳與移除照片", () => {
  expect(productFormCapabilities(false, "product-1", false)).toEqual({
    fieldsDisabled: true, showPhotos: true, canSelectPhotos: true, retryPhotos: true,
  })
  expect(productFormCapabilities(false, null, false)).toEqual({
    fieldsDisabled: false, showPhotos: true, canSelectPhotos: true, retryPhotos: false,
  })
  expect(productFormCapabilities(false, "product-1", true)).toEqual({
    fieldsDisabled: true, showPhotos: true, canSelectPhotos: false, retryPhotos: true,
  })
  expect(productFormCapabilities(true, null, false)).toEqual({
    fieldsDisabled: false, showPhotos: false, canSelectPhotos: false, retryPhotos: false,
  })
})
