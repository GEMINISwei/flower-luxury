import type { ModuleManifest, ProtectedRoute } from "@/shared/module"

export const BRANDS_PATH = "/brands"

const BRANDS_ROUTE = {
  path: BRANDS_PATH, label: { zh: "品牌", en: "Brands" }, group: "user", section: null, requires: ["brands:read"], navIcon: "brands", showInNav: true,
} as const satisfies ProtectedRoute

export const BRANDS_MODULE = {
  name: "brands",
  protectedRoutes: [BRANDS_ROUTE],
} as const satisfies ModuleManifest
