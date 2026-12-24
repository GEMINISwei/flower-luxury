import { randomUUID } from "node:crypto"
import { expect, type Browser, type Page } from "@playwright/test"
import { SIGNED_OUT, createUser, login, test } from "../support"

/** 建立只有指定權限的角色與帳號, 回傳用那個帳號登入的頁面。 */
async function signInWith(page: Page, browser: Browser, label: string, permissions: [string, string][]) {
  const roleName = `E2E ${label} ${randomUUID().slice(0, 8)}`
  await page.goto("/admin/roles")
  await page.getByRole("button", { name: "新增角色" }).click()
  const dialog = page.getByRole("dialog")
  await dialog.getByLabel("名稱").fill(roleName)
  await dialog.getByRole("button", { name: "建立", exact: true }).click()
  await expect(dialog).toBeHidden()
  await page.getByRole("row").filter({ hasText: roleName })
    .getByRole("button", { name: "操作選單" }).click()
  await page.getByRole("menuitem", { name: "管理權限" }).click()
  for (const [category, permission] of permissions) {
    // 每個分類都有「查看」: 找同時有分類名稱與勾選框的最內層區塊。
    await page.locator("div")
      .filter({ has: page.getByText(category, { exact: true }) })
      .filter({ has: page.getByRole("checkbox") })
      .last().getByLabel(permission, { exact: true }).check()
  }
  await page.getByRole("button", { name: "儲存" }).click()
  await expect(page).toHaveURL("/admin/roles")

  const account = await createUser(browser, "catalog", roleName)
  const context = await browser.newContext({ storageState: SIGNED_OUT })
  const memberPage = await context.newPage()
  await login(memberPage, account)
  return memberPage
}

const PAGES = [
  { path: "/brands", title: "品牌", create: "新增品牌", required: "請輸入品牌名稱" },
  { path: "/vendors", title: "廠商", create: "新增廠商", required: "請填寫廠商名稱" },
]

for (const { path, title, create, required } of PAGES) {
  test(`有修改權限的人可以新增、編輯、停用與刪除${title}`, async ({ page, browser }) => {
    const name = `E2E ${title} ${randomUUID().slice(0, 8)}`
    const member = await signInWith(page, browser, `${title}編輯`, [[title, "新增、修改與刪除"]])
    await member.getByRole("link", { name: title, exact: true }).click()
    await expect(member).toHaveURL(path)

    await member.getByRole("button", { name: create, exact: true }).click()
    const dialog = member.getByRole("dialog")
    await dialog.getByRole("button", { name: "儲存", exact: true }).click()
    await expect(dialog.getByText(required, { exact: true })).toBeVisible()
    await dialog.getByLabel("名稱").fill(` ${name} `)
    await dialog.getByRole("button", { name: "儲存", exact: true }).click()
    await expect(dialog).toBeHidden()
    const row = member.getByRole("row").filter({ hasText: name })
    await expect(row.getByRole("cell", { name, exact: true })).toBeVisible()

    await row.getByRole("button", { name: "編輯", exact: true }).click()
    await dialog.getByRole("combobox", { name: "狀態" }).selectOption({ label: "停用" })
    await dialog.getByRole("button", { name: "儲存", exact: true }).click()
    await expect(dialog).toBeHidden()
    await expect(row.getByRole("cell", { name: "停用", exact: true })).toBeVisible()

    await row.getByRole("button", { name: "刪除", exact: true }).click()
    await dialog.getByRole("button", { name: "取消", exact: true }).click()
    await expect(row).toBeVisible()
    await row.getByRole("button", { name: "刪除", exact: true }).click()
    await dialog.getByRole("button", { name: "刪除", exact: true }).click()
    await expect(row).toHaveCount(0)
    await member.context().close()
  })
}

test("只有查看權限的人看得到品牌與廠商，但沒有任何操作；沒有權限的看不到也進不去", async ({ page, browser }) => {
  const brand = `E2E 唯讀品牌 ${randomUUID().slice(0, 8)}`
  await page.goto("/brands")
  await page.getByRole("button", { name: "新增品牌", exact: true }).click()
  await page.getByRole("dialog").getByLabel("名稱").fill(brand)
  await page.getByRole("dialog").getByRole("button", { name: "儲存", exact: true }).click()
  await expect(page.getByRole("dialog")).toBeHidden()

  const viewer = await signInWith(page, browser, "品牌查看", [["品牌", "查看"]])
  await viewer.goto("/brands")
  await expect(viewer.getByRole("row").filter({ hasText: brand })).toBeVisible()
  await expect(viewer.getByRole("columnheader", { name: "操作" })).toHaveCount(0)
  for (const name of ["新增品牌", "編輯", "刪除"]) {
    await expect(viewer.getByRole("button", { name, exact: true })).toHaveCount(0)
  }

  await expect(viewer.getByRole("link", { name: "廠商", exact: true })).toHaveCount(0)
  await viewer.goto("/vendors")
  await expect(viewer).toHaveURL("/")
  await viewer.context().close()
})
