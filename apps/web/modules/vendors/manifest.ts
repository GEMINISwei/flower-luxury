import type { ModuleManifest, ProtectedRoute } from "@/shared/module"

export const VENDORS_PATH = "/vendors"

const VENDORS_ROUTE = {
  path: VENDORS_PATH, label: { zh: "廠商", en: "Vendors" }, group: "user", section: null, requires: ["vendors:read"], navIcon: "vendors", showInNav: true,
} as const satisfies ProtectedRoute

export const VENDORS_MODULE = {
  name: "vendors",
  protectedRoutes: [VENDORS_ROUTE],
} as const satisfies ModuleManifest
