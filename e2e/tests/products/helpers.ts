import { expect, type Page } from "@playwright/test"

export async function createBrand(page: Page, name: string) {
  await page.goto("/brands")
  await page.getByRole("button", { name: "新增品牌", exact: true }).click()
  const dialog = page.getByRole("dialog")
  await dialog.getByLabel("名稱").fill(name)
  await dialog.getByRole("button", { name: "儲存", exact: true }).click()
  await expect(dialog).toBeHidden()
}

type ProductValues = {
  name: string; brand: string; model?: string; serial?: string; color?: string; year?: string
}

/** 在新增商品頁填好並儲存, 結束時停在商品詳情。 */
export async function createProduct(page: Page, values: ProductValues) {
  await page.getByRole("combobox", { name: /^名稱/ }).fill(values.name)
  await page.getByRole("combobox", { name: /^品牌/ }).selectOption({ label: values.brand })
  await page.getByRole("combobox", { name: /^分類/ }).selectOption("包包")
  await page.getByRole("combobox", { name: "型號" }).fill(values.model ?? "")
  await page.getByRole("combobox", { name: "序號" }).fill(values.serial ?? "")
  await page.getByRole("combobox", { name: "顏色" }).fill(values.color ?? "")
  await page.getByLabel("年份").fill(values.year ?? "")
  await page.getByLabel(/^成本（新臺幣）/).fill("3000")
  await page.getByRole("button", { name: "儲存", exact: true }).click()
  await expect(page).toHaveURL(/\/products\/[0-9a-f-]{36}$/)
  await expect(page.getByRole("heading", { name: values.name, exact: true })).toBeVisible()
}

/** 篩選在操作多於三個時收進選單。 */
export async function openFilters(page: Page) {
  const header = page.locator("header")
  const direct = header.getByRole("button", { name: "篩選", exact: true })
  const menu = header.getByRole("button", { name: "操作選單", exact: true })
  await expect(direct.or(menu)).toBeVisible()
  if (await direct.isVisible()) await direct.click()
  else {
    await menu.click()
    await page.getByRole("menuitem", { name: "篩選", exact: true }).click()
  }
  return page.getByRole("dialog", { name: "搜尋", exact: true })
}
