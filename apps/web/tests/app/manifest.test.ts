/** manifest 是 JSON, 吃不到 `var()`: 換主題漏改時只有裝了 PWA 的人看得到, 所以由測試比對。 */

import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { expect, it } from "vitest"
import manifest from "@/app/manifest"

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..")

it("PWA 的主題色與啟動畫面底色等於 theme.css 的底色", () => {
  const theme = fs.readFileSync(path.join(WEB, "app/theme.css"), "utf8")
  const background = theme.match(/^\s*--color-bg-app:\s*(#[0-9A-F]{6});/im)?.[1]

  expect(background).toBeDefined()
  expect(manifest()).toMatchObject({ theme_color: background, background_color: background })
})

it("PWA 圖示的檔案都存在", () => {
  for (const icon of manifest().icons ?? []) {
    expect(fs.existsSync(path.join(WEB, "public", icon.src)), icon.src).toBe(true)
  }
})
