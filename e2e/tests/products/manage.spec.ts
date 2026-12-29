import { randomUUID } from "node:crypto"
import { expect } from "@playwright/test"
import { signInWith, test } from "../support"
import { createBrand, createProduct, openFilters } from "./helpers"

test("有修改權限的人可以建檔、編輯、篩選與刪除商品，並看到歷程", async ({ page, browser }) => {
  const id = randomUUID().slice(0, 8)
  const brand = `E2E 品牌 ${id}`
  await createBrand(page, brand)
  const member = await signInWith(page, browser, "商品編輯", [["商品", "新增、修改與刪除"]])
  // 登入後直接到第一個有權限的頁面。
  await expect(member).toHaveURL("/products")

  await member.getByRole("button", { name: "新增商品", exact: true }).click()
  await expect(member).toHaveURL("/products/new")
  await member.getByRole("button", { name: "儲存", exact: true }).click()
  await expect(member.getByText("此欄位為必填", { exact: true })).toHaveCount(3)
  const name = `E2E 手袋 ${id}`
  await createProduct(member, { name, brand, serial: `SN-${id}` })
  const detailUrl = member.url()
  await expect(member.getByText(/^LX\d{8}[A-Z0-9]{5}$/).first()).toBeVisible()

  await member.getByRole("button", { name: "查看商品歷程", exact: true }).click()
  await expect(member).toHaveURL(`${detailUrl}/history`)
  await expect(member.getByRole("heading", { name: "流向記錄", exact: true })).toBeVisible()
  await expect(member.getByRole("listitem").filter({ hasText: "未收購" })).toBeVisible()
  await member.getByRole("link", { name: "返回商品詳情", exact: true }).click()

  await member.getByRole("button", { name: "編輯商品", exact: true }).click()
  const dialog = member.getByRole("dialog")
  await dialog.getByRole("combobox", { name: /^名稱/ }).fill(`${name} 改`)
  await dialog.getByRole("button", { name: "儲存", exact: true }).click()
  await expect(dialog).toBeHidden()
  await expect(member.getByRole("heading", { name: `${name} 改`, exact: true })).toBeVisible()

  await member.goto("/products")
  const filters = await openFilters(member)
  await filters.getByLabel("名稱、SKU 或序號", { exact: true }).fill(`SN-${id}`)
  await filters.getByRole("button", { name: "篩選", exact: true }).click()
  await expect(member).toHaveURL(new RegExp(`keyword=SN-${id}`))
  await member.getByRole("link").filter({ hasText: `${name} 改` }).click()

  await member.getByRole("button", { name: "刪除商品", exact: true }).click()
  await dialog.getByRole("button", { name: "取消", exact: true }).click()
  await expect(member).toHaveURL(detailUrl)
  await member.getByRole("button", { name: "刪除商品", exact: true }).click()
  await dialog.getByRole("button", { name: "刪除商品", exact: true }).click()
  await expect(member).toHaveURL(new RegExp(`/products\\?keyword=SN-${id}`))
  await expect(member.getByText("尚無符合條件的商品", { exact: true })).toBeVisible()
  for (const url of [detailUrl, `${detailUrl}/history`]) {
    await member.goto(url)
    await expect(member.getByRole("heading", { name: "找不到頁面", exact: true })).toBeVisible()
  }
  await member.context().close()
})

test("只有查看權限的人看得到商品與歷程，但不能新增、編輯或刪除", async ({ page, browser }) => {
  const id = randomUUID().slice(0, 8)
  await createBrand(page, `E2E 品牌 ${id}`)
  await page.goto("/products/new")
  await createProduct(page, { name: `E2E 唯讀手袋 ${id}`, brand: `E2E 品牌 ${id}` })
  const detailUrl = page.url()

  const viewer = await signInWith(page, browser, "商品查看", [["商品", "查看"]])
  await expect(viewer.getByRole("link").filter({ hasText: `E2E 唯讀手袋 ${id}` })).toBeVisible()
  await expect(viewer.getByRole("button", { name: "新增商品" })).toHaveCount(0)
  await viewer.goto(detailUrl)
  await expect(viewer.getByRole("button", { name: "查看商品歷程" })).toBeVisible()
  await expect(viewer.getByRole("button", { name: "編輯商品" })).toHaveCount(0)
  await expect(viewer.getByRole("button", { name: "刪除商品" })).toHaveCount(0)
  await viewer.goto("/products/new")
  await expect(viewer).toHaveURL("/products")
  await viewer.context().close()
})

test("沒有商品權限的人看不到商品，直接輸入網址會回到自己有權限的頁面", async ({ page, browser }) => {
  const member = await signInWith(page, browser, "只有廠商", [["廠商", "查看"]])
  await expect(member).toHaveURL("/vendors")
  await expect(member.getByRole("link", { name: "商品", exact: true })).toHaveCount(0)
  for (const path of ["/products", "/products/new"]) {
    await member.goto(path)
    await expect(member).toHaveURL("/vendors")
  }
  await member.context().close()
})

test("停用的品牌留在原本的商品上，新商品不能選", async ({ page }) => {
  const id = randomUUID().slice(0, 8)
  const brand = `E2E 停用品牌 ${id}`
  await createBrand(page, brand)
  await page.goto("/products/new")
  await createProduct(page, { name: `E2E 手袋 ${id}`, brand })
  const detailUrl = page.url()
  await page.goto("/brands")
  const row = page.getByRole("row").filter({ hasText: brand })
  // 被商品引用的品牌不能刪除。
  await expect(row.getByRole("button", { name: "刪除", exact: true })).toHaveCount(0)
  await row.getByRole("button", { name: "編輯", exact: true }).click()
  await page.getByRole("dialog").getByRole("combobox", { name: "狀態" }).selectOption("false")
  await page.getByRole("dialog").getByRole("button", { name: "儲存", exact: true }).click()
  await expect(page.getByRole("dialog")).toBeHidden()

  await page.goto(detailUrl)
  await page.getByRole("button", { name: "編輯商品", exact: true }).click()
  await expect(page.getByRole("dialog").getByRole("option", { name: brand })).toHaveCount(1)
  await page.goto("/products/new")
  await expect(page.getByRole("combobox", { name: /^名稱/ })).toBeVisible()
  await expect(page.getByRole("option", { name: brand })).toHaveCount(0)
})

test("名稱、型號、序號與顏色可以從既有的值點選", async ({ page }) => {
  const id = randomUUID().slice(0, 8)
  const brand = `E2E 建議品牌 ${id}`
  await createBrand(page, brand)
  const values = { 名稱: `Bag ${id}`, 型號: `Model ${id}`, 序號: `Serial ${id}`, 顏色: `Rose ${id}` }
  await page.goto("/products/new")
  await createProduct(page, {
    name: values.名稱, brand, model: values.型號, serial: values.序號, color: values.顏色,
  })

  await page.goto("/products/new")
  for (const [label, value] of Object.entries(values)) {
    const input = page.getByRole("combobox", { name: new RegExp(`^${label}`) })
    await input.fill(value.slice(0, -2).toUpperCase())
    await page.getByRole("option", { name: value, exact: true }).click()
    await expect(input).toHaveValue(value)
  }
  for (const field of await page.locator("form").locator("input, textarea").all()) {
    await expect(field).toHaveAttribute("autocomplete", "off")
  }
})
