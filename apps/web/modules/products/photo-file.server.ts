import "server-only"
import { api } from "@/shared/api/client.server"
import type { PhotoSize } from "./types"

// 瀏覽器讀得到的後端內容只有這兩支: 路徑寫死, 只收 GET, 登入與查看權限由後端檢查。
// 不要改成依參數決定後端路徑, 那會變成通往整個後端的代理 (docs/project/decisions.md 第 5 條)。

type PhotoContext = { params: Promise<{ id: string }> }
type BackendFile = { data?: ReadableStream<Uint8Array> | null; response: Response }

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i
const FORWARDED = ["content-type", "content-length", "content-disposition"]

function empty(status: number): Response {
  return new Response(null, { status, headers: { "cache-control": "private, no-store" } })
}

async function forward(
  { params }: PhotoContext, read: (photoId: string) => Promise<BackendFile>,
): Promise<Response> {
  const { id } = await params
  if (!UUID.test(id)) return empty(404)
  const { data, response } = await read(id)
  if (!response.ok) return empty(response.status)
  const headers = new Headers({ "cache-control": "private, no-store", vary: "Cookie" })
  for (const name of FORWARDED) {
    const value = response.headers.get(name)
    if (value) headers.set(name, value)
  }
  return new Response(data, { headers })
}

export async function getPhotoFile(request: Request, context: PhotoContext): Promise<Response> {
  // 不認得的尺寸由後端拒絕。
  const size = new URL(request.url).searchParams.get("size") as PhotoSize | null
  return forward(context, (photo_id) => api.GET("/api/products/photos/{photo_id}/file", {
    params: { path: { photo_id }, query: { size: size ?? "full" } }, parseAs: "stream",
  }))
}

export async function getPhotoOriginal(_: Request, context: PhotoContext): Promise<Response> {
  return forward(context, (photo_id) => api.GET("/api/products/photos/{photo_id}/download", {
    params: { path: { photo_id } }, parseAs: "stream",
  }))
}
