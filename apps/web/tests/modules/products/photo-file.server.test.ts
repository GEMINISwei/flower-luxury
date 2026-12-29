import { beforeEach, expect, it, vi } from "vitest"

const cookies = vi.hoisted(() => new Map([["access_token", "jwt-token"]]))
vi.mock("next/headers", () => ({
  cookies: async () => ({
    get: (name: string) => {
      const value = cookies.get(name)
      return value === undefined ? undefined : { value }
    },
  }),
  headers: async () => new Headers(),
}))

import { getPhotoFile, getPhotoOriginal } from "@/modules/products/photo-file.server"

const ID = "11111111-1111-4111-8111-111111111111"
const context = (id = ID) => ({ params: Promise.resolve({ id }) })
const request = (query = "") => new Request(`http://web/products/photos/${ID}/file${query}`)
const backend = vi.fn<(request: Request) => Promise<Response>>()

beforeEach(() => {
  backend.mockReset()
  vi.stubGlobal("fetch", backend)
})

it("帶著登入身分讀取指定尺寸，內容照轉且不留快取", async () => {
  backend.mockResolvedValue(new Response("image bytes", {
    headers: { "content-type": "image/webp", "x-internal": "secret" },
  }))

  const response = await getPhotoFile(request("?size=128"), context())

  const sent = backend.mock.calls[0][0]
  expect(new URL(sent.url).pathname).toBe(`/api/products/photos/${ID}/file`)
  expect(new URL(sent.url).search).toBe("?size=128")
  expect(sent.headers.get("authorization")).toBe("Bearer jwt-token")
  expect(await response.text()).toBe("image bytes")
  expect(Object.fromEntries(response.headers)).toEqual({
    "content-type": "image/webp", "cache-control": "private, no-store", vary: "Cookie",
  })
})

it("沒指定尺寸時讀大圖", async () => {
  backend.mockResolvedValue(new Response("image"))
  await getPhotoFile(request(), context())
  expect(new URL(backend.mock.calls[0][0].url).search).toBe("?size=full")
})

it("下載原圖保留原始檔名", async () => {
  const disposition = "attachment; filename*=utf-8''%E5%8E%9F%E5%9C%96.heic"
  backend.mockResolvedValue(new Response("original", {
    headers: { "content-type": "image/heic", "content-disposition": disposition },
  }))

  const response = await getPhotoOriginal(request(), context())

  expect(new URL(backend.mock.calls[0][0].url).pathname)
    .toBe(`/api/products/photos/${ID}/download`)
  expect(response.headers.get("content-disposition")).toBe(disposition)
  expect(await response.text()).toBe("original")
})

it.each([401, 403, 404, 422])("後端拒絕時只轉出狀態碼 %i", async (status) => {
  backend.mockResolvedValue(Response.json({ message: "內部訊息" }, { status }))
  const response = await getPhotoFile(request(), context())
  expect(response.status).toBe(status)
  expect(await response.text()).toBe("")
})

it("不是照片編號的路徑不會送到後端", async () => {
  for (const id of ["..", "../../users", "main"]) {
    expect((await getPhotoFile(request(), context(id))).status).toBe(404)
  }
  expect(backend).not.toHaveBeenCalled()
})
