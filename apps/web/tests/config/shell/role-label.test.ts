import { describe, expect, it } from "vitest"
import { accountRoleLabel } from "@/config/shell/role-label"

const role = (name: string, code: string | null = null, is_disabled = false) =>
  ({ id: name, name, code, is_disabled })

describe("accountRoleLabel", () => {
  it("顯示角色自己的名稱，多個角色用頓號隔開", () => {
    expect(accountRoleLabel([role("店長")], "zh")).toBe("店長")
    expect(accountRoleLabel([role("店長"), role("會計")], "zh")).toBe("店長、會計")
    expect(accountRoleLabel([role("店長"), role("會計")], "en")).toBe("店長, 會計")
  })

  it("超級管理者跟著語系顯示，不用資料庫裡的名稱", () => {
    expect(accountRoleLabel([role("Super Admin", "super_admin")], "zh")).toBe("超級管理者")
  })

  it("停用的角色沒有作用，不列出來", () => {
    expect(accountRoleLabel([role("店長", null, true), role("員工")], "zh")).toBe("員工")
  })

  it("沒有任何可用的角色時顯示未指派", () => {
    expect(accountRoleLabel([], "zh")).toBe("未指派角色")
    expect(accountRoleLabel([role("店長", null, true)], "en")).toBe("No role")
  })
})
