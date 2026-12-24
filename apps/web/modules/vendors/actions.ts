"use server"

import { api, call } from "@/shared/api/client.server"
import { VENDORS_PATH } from "./manifest"
import type { VendorCreate, VendorUpdate } from "./types"

const refresh = { revalidate: VENDORS_PATH }

export async function createVendor(data: VendorCreate) {
  return call(api.POST("/api/vendors", { body: data }), refresh)
}

export async function updateVendor(id: string, data: VendorUpdate) {
  return call(
    api.PUT("/api/vendors/{vendor_id}", { params: { path: { vendor_id: id } }, body: data }),
    refresh,
  )
}

export async function deleteVendor(id: string) {
  return call(
    api.DELETE("/api/vendors/{vendor_id}", { params: { path: { vendor_id: id } } }),
    refresh,
  )
}
