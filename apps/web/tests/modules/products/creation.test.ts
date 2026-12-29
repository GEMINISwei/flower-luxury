import { expect, it, vi } from "vitest"
import type { ApiResult } from "@/shared/api/types"
import { saveProductWithPhotos } from "@/modules/products/creation"

const created: ApiResult<{ id: string }> = { ok: true, data: { id: "product-1" } }
const failed: ApiResult<never> = {
  ok: false,
  error: { status: 422, code: "rejected", message: "Rejected", requestId: "", fields: {} },
}
const photo = new File(["photo"], "camera.jpg", { type: "image/jpeg" })

function dependencies() {
  return {
    productId: null,
    save: vi.fn(async () => created),
    upload: vi.fn<(id: string, body: FormData) => Promise<ApiResult<unknown>>>()
      .mockResolvedValue({ ok: true, data: {} }),
    onCreated: vi.fn<(id: string) => void>(),
  }
}

it("未選照片可直接建立商品", async () => {
  const deps = dependencies()
  expect(await saveProductWithPhotos({ ...deps, files: [] })).toEqual(created)
  expect(deps.save).toHaveBeenCalledOnce()
  expect(deps.upload).not.toHaveBeenCalled()
})

it("先建立商品並記住編號，再把所有選取與拍攝的照片傳到同一個商品", async () => {
  const deps = dependencies()
  const second = new File(["second"], "library.heic", { type: "image/heic" })
  expect(await saveProductWithPhotos({ ...deps, files: [photo, second] })).toEqual(created)
  const [id, body] = deps.upload.mock.calls[0]
  expect(id).toBe("product-1")
  expect(body.getAll("files")).toEqual([photo, second])
  expect(deps.onCreated).toHaveBeenCalledWith("product-1")
  expect(deps.onCreated.mock.invocationCallOrder[0])
    .toBeLessThan(deps.upload.mock.invocationCallOrder[0])
})

it("商品建立失敗不傳照片且不記錄商品編號", async () => {
  const deps = dependencies()
  const result = await saveProductWithPhotos({ ...deps, files: [photo], save: async () => failed })
  expect(result).toEqual(failed)
  expect(deps.upload).not.toHaveBeenCalled()
  expect(deps.onCreated).not.toHaveBeenCalled()
})

it("照片失敗後用已建立的編號重試，不重複建檔", async () => {
  const deps = dependencies()
  deps.upload.mockResolvedValueOnce(failed)
  expect(await saveProductWithPhotos({ ...deps, files: [photo] })).toEqual(failed)
  const productId = deps.onCreated.mock.calls[0][0]
  expect(await saveProductWithPhotos({ ...deps, files: [photo], productId })).toEqual(created)
  expect(deps.save).toHaveBeenCalledOnce()
  expect(deps.upload.mock.calls.map(([id]) => id)).toEqual(["product-1", "product-1"])
})

it("上傳連線中斷前已記錄商品編號供重試", async () => {
  const deps = dependencies()
  deps.upload.mockRejectedValueOnce(new Error("Offline"))
  await expect(saveProductWithPhotos({ ...deps, files: [photo] })).rejects.toThrow("Offline")
  expect(deps.onCreated).toHaveBeenCalledWith("product-1")
})

it("移除全部待傳照片後可以直接完成", async () => {
  const deps = dependencies()
  expect(await saveProductWithPhotos({ ...deps, files: [], productId: "product-1" }))
    .toEqual(created)
  expect(deps.save).not.toHaveBeenCalled()
  expect(deps.upload).not.toHaveBeenCalled()
})
