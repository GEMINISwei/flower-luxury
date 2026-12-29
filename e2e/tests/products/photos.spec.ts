import { randomUUID } from "node:crypto"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { expect, type Page } from "@playwright/test"
import { logout, signInWith, test } from "../support"
import { createBrand, createProduct } from "./helpers"

const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAIAAAB/FOjAAAAAFklEQVR4nGP8z0AaYCJRPcOoBgYiAACTUAEPHJZO1QAAAABJRU5ErkJggg==", "base64")
const photo = (name: string) => ({ name, mimeType: "image/png", buffer: png })
const heic = path.join(import.meta.dirname, "../fixtures/IMG_2682.heic")

/** 用超管建好品牌, 讓 `creator` 停在新增商品頁; 回傳這個測試專用的名稱。 */
async function openNewProduct(page: Page, label: string, creator = page) {
  const id = randomUUID().slice(0, 8)
  const brand = `E2E 照片品牌 ${id}`
  await createBrand(page, brand)
  await creator.goto("/products/new")
  return { brand, name: `E2E ${label} ${id}` }
}

function chooser(page: Page, label = "上傳") {
  return page.getByLabel(label, { exact: true }).and(page.locator("input"))
}

async function openGallery(page: Page) {
  await page.getByRole("button", { name: "查看商品照片", exact: true }).click()
  const gallery = page.getByRole("dialog", { name: "商品照片", exact: true })
  return { gallery, images: gallery.getByRole("img", { name: /預覽商品照片/ }) }
}

test("新增商品時一起上傳照片，之後可以設主圖、刪除並下載一模一樣的原圖", async ({ page }) => {
  const values = await openNewProduct(page, "照片手袋")
  await chooser(page).setInputFiles(photo("front.png"))
  await chooser(page, "直接拍照").setInputFiles(photo("camera.png"))
  for (const name of ["front.png", "camera.png"]) {
    await expect(page.getByRole("img", { name, exact: true })).toBeVisible()
  }
  await createProduct(page, values)

  const { gallery, images } = await openGallery(page)
  await expect(images).toHaveCount(2)
  await expect(images.first()).toHaveJSProperty("naturalWidth", 640)
  const first = await images.first().getAttribute("src")
  const download = gallery.getByRole("link", { name: "下載原圖", exact: true }).first()
  const response = await page.request.get((await download.getAttribute("href"))!)
  expect(response.headers()).toMatchObject({
    "content-type": "image/png", "cache-control": "private, no-store",
    "content-disposition": expect.stringContaining("front.png"),
  })
  expect(response.headers().vary).toContain("Cookie")
  expect(await response.body()).toEqual(png)

  await gallery.getByRole("button", { name: "設為主圖", exact: true }).click()
  await expect(images.first()).not.toHaveAttribute("src", first!)
  await gallery.getByRole("button", { name: "刪除", exact: true }).click()
  const confirm = page.getByRole("dialog", { name: "刪除", exact: true })
  await confirm.getByRole("button", { name: "取消", exact: true }).click()
  await expect(images).toHaveCount(2)
  await gallery.getByRole("button", { name: "刪除", exact: true }).click()
  await confirm.getByRole("button", { name: "刪除", exact: true }).click()
  await expect(images).toHaveCount(1)
})

test("照片無效時保留已建立的商品，移除後可以補傳而不會重複建檔", async ({ page }) => {
  const { name, brand } = await openNewProduct(page, "補傳手袋")
  await chooser(page).setInputFiles({
    name: "invalid.png", mimeType: "image/png", buffer: Buffer.from("invalid image"),
  })
  await page.getByRole("combobox", { name: /^名稱/ }).fill(name)
  await page.getByRole("combobox", { name: /^品牌/ }).selectOption({ label: brand })
  await page.getByRole("combobox", { name: /^分類/ }).selectOption("包包")
  await page.getByLabel(/^成本（新臺幣）/).fill("100")
  await page.getByRole("button", { name: "儲存", exact: true }).click()
  await expect(page.getByRole("alert")
    .filter({ hasText: "請選擇有效的 JPEG、PNG、WebP 或 HEIC 照片" })).toBeVisible()
  await expect(page.getByRole("combobox", { name: /^名稱/ })).toBeDisabled()
  const detail = await page.getByRole("link", { name: "商品詳情", exact: true }).getAttribute("href")

  await page.getByRole("button", { name: "移除照片", exact: true }).click()
  await chooser(page).setInputFiles(photo("retry.png"))
  await page.getByRole("button", { name: "繼續儲存照片", exact: true }).click()
  await expect(page).toHaveURL(detail!)
  await expect(page.getByRole("button", { name: "查看商品照片", exact: true })).toBeVisible()
  await page.goto(`/products?keyword=${encodeURIComponent(name)}`)
  await expect(page.getByRole("link").filter({ hasText: name })).toHaveCount(1)
})

test("iPhone 的 HEIC 照片依畫面需要的尺寸載入，登出後讀不到", async ({
  page: adminPage, browser,
}) => {
  test.slow()
  // 最後要登出: 用自己的帳號, 登出超管會撤銷其他 worker 的 session。
  const page = await signInWith(adminPage, browser, "照片", [["商品", "新增、修改與刪除"]])
  const values = await openNewProduct(adminPage, "HEIC 手袋", page)
  await chooser(page).setInputFiles(heic)
  const requests: string[] = []
  page.on("request", (request) => {
    if (request.url().includes("/products/photos/")) requests.push(request.url())
  })
  await createProduct(page, values)

  await expect(page.getByRole("img", { name: values.name, exact: true }))
    .toHaveJSProperty("naturalWidth", 320)
  const { gallery, images } = await openGallery(page)
  await expect(images).toHaveJSProperty("naturalWidth", 640)
  // 點開之前只載入預覽, 不載入大圖。
  expect(requests.length).toBeGreaterThan(0)
  expect(requests.every((url) => new URL(url).searchParams.has("size"))).toBe(true)
  const popup = page.waitForEvent("popup")
  await gallery.getByRole("link", { name: /預覽商品照片/ }).click()
  const full = await popup
  await expect(full.getByRole("img")).toHaveJSProperty("naturalWidth", 2048)
  const fullUrl = full.url()
  await full.close()
  const originalUrl = await gallery.getByRole("link", { name: "下載原圖" }).getAttribute("href")
  const original = await page.request.get(originalUrl!)
  expect((await original.body()).equals(await readFile(heic))).toBe(true)
  await gallery.getByRole("button", { name: "關閉", exact: true }).click()

  await page.goto(`/products?keyword=${encodeURIComponent(values.name)}`)
  const row = page.getByRole("row").filter({ hasText: values.name })
  await expect(row.locator("img")).toHaveJSProperty("naturalWidth", 128)

  await logout(page)
  for (const url of [fullUrl, originalUrl!]) {
    const response = await page.request.get(url, { maxRedirects: 0 })
    expect(response.status()).toBe(307)
    expect(response.headers().location).toContain("/login")
  }
  await page.context().close()
})

test("只有查看權限的人可以看與下載照片，不能上傳、設主圖或刪除；沒有權限的人讀不到", async ({
  page, browser,
}) => {
  const values = await openNewProduct(page, "唯讀照片")
  await chooser(page).setInputFiles([photo("a.png"), photo("b.png")])
  await createProduct(page, values)

  const viewer = await signInWith(page, browser, "照片查看", [["商品", "查看"]])
  await viewer.goto(`/products?keyword=${encodeURIComponent(values.name)}`)
  await viewer.getByRole("link").filter({ hasText: values.name }).click()
  const { gallery, images } = await openGallery(viewer)
  await expect(images).toHaveCount(2)
  await expect(gallery.getByRole("link", { name: "下載原圖", exact: true })).toHaveCount(2)
  for (const name of ["上傳", "直接拍照", "設為主圖", "刪除"]) {
    await expect(gallery.getByRole("button", { name, exact: true })).toHaveCount(0)
  }
  const source = await images.first().getAttribute("src")
  expect((await viewer.request.get(source!)).status()).toBe(200)
  await viewer.context().close()

  const outsider = await signInWith(page, browser, "無商品權限", [["廠商", "查看"]])
  expect((await outsider.request.get(source!)).status()).toBe(403)
  await outsider.context().close()
})
