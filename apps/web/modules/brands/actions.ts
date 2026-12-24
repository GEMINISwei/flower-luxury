"use server"

import { api, call } from "@/shared/api/client.server"
import { BRANDS_PATH } from "./manifest"
import type { BrandUpdate } from "./types"

const refresh = { revalidate: BRANDS_PATH }

export async function createBrand(data: { name: string }) {
  return call(api.POST("/api/brands", { body: data }), refresh)
}

export async function updateBrand(id: string, data: BrandUpdate) {
  return call(
    api.PUT("/api/brands/{brand_id}", { params: { path: { brand_id: id } }, body: data }),
    refresh,
  )
}

export async function deleteBrand(id: string) {
  return call(
    api.DELETE("/api/brands/{brand_id}", { params: { path: { brand_id: id } } }),
    refresh,
  )
}
