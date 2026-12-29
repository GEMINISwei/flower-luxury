import { randomUUID } from "node:crypto"
import { expect, type BrowserContext } from "@playwright/test"
import { ADMIN_STATE, test } from "../support"
import { createBrand, createProduct, openFilters } from "./helpers"

// 預設載入超管的登入狀態 (playwright.config.ts)。
const fixtureId = randomUUID().slice(0, 8)
const prefix = `Remember Item ${fixtureId}`
const brand = `Remember Brand ${fixtureId}`

async function seedProducts(context: BrowserContext) {
  await createBrand(await context.newPage(), brand)
  // 分三頁同時建, 每次走完整的表單, 一頁做完 23 筆太久。
  await Promise.all([0, 1, 2].map(async (lane) => {
    const page = await context.newPage()
    for (let index = lane; index < 23; index += 3) {
      await page.goto("/products/new")
      await createProduct(page, { name: `${prefix} ${index}`, brand, color: "black", year: "2026" })
    }
  }))
}

// 這個檔案的測試都看同一批商品: 先建好, 各測試只讀不改, 不依賴彼此的結果。
test.beforeAll(async ({ browser }) => {
  test.setTimeout(180_000)
  const context = await browser.newContext({ storageState: ADMIN_STATE })
  try {
    await seedProducts(context)
  } finally { await context.close() }
})

test("商品篩選在重整與同裝置重新開啟後保留且可清除", async ({ page, browser }) => {
  await page.goto("/products")
  let dialog = await openFilters(page)
  await dialog.getByLabel("名稱、SKU 或序號", { exact: true }).fill(prefix)
  await dialog.getByRole("combobox", { name: "品牌", exact: true }).selectOption({ label: brand })
  await dialog.getByRole("combobox", { name: "分類", exact: true }).selectOption("包包")
  await dialog.getByRole("combobox", { name: "狀態", exact: true }).selectOption("not_acquired")
  await dialog.getByLabel("顏色", { exact: true }).fill("black")
  await dialog.getByLabel("年份", { exact: true }).fill("2026")
  await dialog.getByRole("button", { name: "篩選", exact: true }).click()
  await expect(page).toHaveURL(/keyword=Remember/)
  const filteredUrl = page.url()
  await page.reload()
  await expect(page).toHaveURL(filteredUrl)
  dialog = await openFilters(page)
  await expect(dialog.getByLabel("名稱、SKU 或序號", { exact: true })).toHaveValue(prefix)
  await expect(dialog.getByLabel("年份", { exact: true })).toHaveValue("2026")
  await dialog.getByRole("button", { name: "關閉", exact: true }).click()
  const reopened = await browser.newContext({ storageState: await page.context().storageState(),
    locale: "zh-TW" })
  try {
    const next = await reopened.newPage()
    await next.goto(new URL("/products", filteredUrl).href)
    await expect(next).toHaveURL(filteredUrl)
    await next.goto(new URL("/products?keyword=explicit", filteredUrl).href)
    dialog = await openFilters(next)
    await expect(dialog.getByLabel("名稱、SKU 或序號", { exact: true })).toHaveValue("explicit")
    await dialog.getByRole("button", { name: "重置", exact: true }).click()
    await dialog.getByRole("button", { name: "篩選", exact: true }).click()
    await expect(next).toHaveURL(new URL("/products", filteredUrl).href)
    await next.goto(new URL("/vendors", filteredUrl).href)
    await next.goto(new URL("/products", filteredUrl).href)
    dialog = await openFilters(next)
    await expect(dialog.getByLabel("名稱、SKU 或序號", { exact: true })).toHaveValue("")
  } finally { await reopened.close() }
})

test("手機從續載商品詳情返回時恢復條件與位置，支援上一頁及詳情重整", { tag: "@mobile-only" }, async ({ page }) => {
  await page.goto(`/products?keyword=${encodeURIComponent(prefix)}`)
  const links = page.getByRole("link").filter({ hasText: prefix })
  await expect(links).toHaveCount(20)
  await links.last().scrollIntoViewIfNeeded()
  await page.getByRole("main").evaluate(() => window.scrollTo(0, document.body.scrollHeight))
  await expect(links).toHaveCount(23)
  const target = links.last()
  const detailHref = await target.getAttribute("href")
  const restored = links.and(page.locator(`[href="${detailHref}"]`))
  const row = page.getByRole("row").filter({ has: restored })
  await target.scrollIntoViewIfNeeded()
  const offset = await row.evaluate((element) => element.getBoundingClientRect().top)
  await target.click()
  await expect(page).toHaveURL(/\/products\/[0-9a-f-]+$/)
  await page.goBack()
  await expect(links).toHaveCount(23)
  await expect(restored).toBeInViewport()
  await expect.poll(async () => Math.abs(await row
    .evaluate((element) => element.getBoundingClientRect().top) - offset)).toBeLessThan(5)
  await restored.click()
  await expect(page).toHaveURL(/\/products\/[0-9a-f-]+$/)
  await page.reload()
  await page.getByRole("link", { name: "返回商品列表", exact: true }).click()
  await expect(page).toHaveURL(/keyword=Remember/)
  await expect(links).toHaveCount(23)
  await expect(restored).toBeInViewport()
})

test("桌面商品詳情返回時保留篩選及原分頁", async ({ page }) => {
  await page.goto(`/products?keyword=${encodeURIComponent(prefix)}`)
  await page.getByRole("link", { name: /下一頁/ }).click()
  await expect(page).toHaveURL(/seq=2/)
  const listUrl = page.url()
  await page.getByRole("link").filter({ hasText: prefix }).last().click()
  await page.getByRole("link", { name: "返回商品列表", exact: true }).click()
  await expect(page).toHaveURL(listUrl)
  await expect(page.getByRole("link").filter({ hasText: prefix })).toHaveCount(3)
})

test("手機從商品詳情返回後按重新整理，回到頂端且只顯示第一頁", { tag: "@mobile-only" }, async ({ page }) => {
  await page.goto(`/products?keyword=${encodeURIComponent(prefix)}`)
  const links = page.getByRole("link").filter({ hasText: prefix })
  await expect(links).toHaveCount(20)
  await page.getByRole("main").evaluate(() => window.scrollTo(0, document.body.scrollHeight))
  await expect(links).toHaveCount(23)
  await links.last().click()
  await expect(page).toHaveURL(/\/products\/[0-9a-f-]+$/)
  await page.goBack()
  await expect(links).toHaveCount(23)
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0)
  await page.locator("header").getByRole("button", { name: "重新整理", exact: true }).click()
  await expect(links).toHaveCount(20)
  await page.waitForLoadState("networkidle")
  await expect(links).toHaveCount(20)
  await expect.poll(() => page.evaluate(() => window.scrollY
    + (document.querySelector("main")?.scrollTop ?? 0))).toBe(0)
})

test("桌面在第二頁且返回過商品詳情時按重新整理，回到第一頁頂端", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 480 })
  await page.goto(`/products?keyword=${encodeURIComponent(prefix)}`)
  await page.getByRole("link", { name: /下一頁/ }).click()
  await expect(page).toHaveURL(/seq=2/)
  await page.getByRole("link").filter({ hasText: prefix }).last().click()
  await page.getByRole("link", { name: "返回商品列表", exact: true }).click()
  await expect(page).toHaveURL(/seq=2/)
  await page.locator("header").getByRole("button", { name: "重新整理", exact: true }).click()
  await expect(page).not.toHaveURL(/seq=|cursor=/)
  await expect(page).toHaveURL(/keyword=Remember/)
  const links = page.getByRole("link").filter({ hasText: prefix })
  await expect(links).toHaveCount(20)
  await page.waitForLoadState("networkidle")
  await expect.poll(() => page.locator("main").evaluate((element) => element.scrollTop)).toBe(0)
})
