import { randomUUID } from "node:crypto"
import { expect } from "@playwright/test"
import { SIGNED_OUT, createUser, login, test } from "../support"

test("手機的「更多」列出帳號操作，切換頁面後收起，也可以登出", { tag: "@mobile-only" }, async ({ browser }) => {
  // 登出會撤銷這個帳號所有裝置的登入, 所以用自己的帳號。
  const account = await createUser(browser, "more")
  const context = await browser.newContext({ storageState: SIGNED_OUT })
  const page = await context.newPage()
  await login(page, account)

  const more = page.getByRole("button", { name: "更多", exact: true })
  await more.click()
  const sheet = page.getByRole("dialog", { name: "更多" })
  await expect(sheet.getByText(account.nickname)).toBeVisible()
  await expect(sheet.getByText("未指派角色")).toBeVisible()
  // 沒有後台權限的人看不到入口。
  await expect(sheet.getByRole("button", { name: "管理後台" })).toHaveCount(0)

  await sheet.getByRole("button", { name: "系統設定" }).click()
  await expect(page).toHaveURL("/settings/system")
  await expect(sheet).toBeHidden()

  await more.click()
  await sheet.getByRole("button", { name: "登出" }).click()
  await expect(page).toHaveURL(/\/login/)
  await context.close()
})

test("側欄顯示登入者的角色名稱", async ({ page, browser }) => {
  const roleName = `E2E 店長 ${randomUUID().slice(0, 8)}`
  await page.goto("/admin/roles")
  await page.getByRole("button", { name: "新增角色" }).click()
  const dialog = page.getByRole("dialog")
  await dialog.getByLabel("名稱").fill(roleName)
  await dialog.getByRole("button", { name: "建立", exact: true }).click()
  await expect(dialog).toBeHidden()
  await expect(page.getByRole("button", { name: "帳號選單" })).toContainText("超級管理者")

  const account = await createUser(browser, "role", roleName)
  const context = await browser.newContext({ storageState: SIGNED_OUT })
  const memberPage = await context.newPage()
  await login(memberPage, account)
  await expect(memberPage.getByRole("button", { name: "帳號選單" })).toContainText(roleName)
  await context.close()
})
