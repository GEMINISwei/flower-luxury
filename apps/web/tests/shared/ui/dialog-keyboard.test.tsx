import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useState } from "react"
import { expect, it } from "vitest"
import { Button, Modal, TextInput } from "@/shared/ui"

it("焦點跑到對話框外面時，按 Tab 會回到對話框裡", async () => {
  render(<><Button>背景</Button><Modal title="測試" open><Button>確定</Button></Modal></>)
  screen.getByRole("button", { name: "背景" }).focus()

  await userEvent.tab()

  expect(screen.getByRole("button", { name: "關閉" })).toHaveFocus()
})

it("含自動聚焦欄位的對話框關閉後還原焦點，重複開關也一樣", async () => {
  function Harness() {
    const [open, setOpen] = useState(false)
    return <><Button onClick={() => setOpen(true)}>開啟</Button>
      <Modal title="測試" open={open} onOpenChange={setOpen}>
        <TextInput label="名稱" autoFocus />
      </Modal></>
  }
  render(<Harness />)
  const trigger = screen.getByRole("button", { name: "開啟" })
  for (let count = 0; count < 2; count++) {
    await userEvent.click(trigger)
    expect(screen.getByLabelText("名稱")).toHaveFocus()
    await userEvent.keyboard("{Escape}")
    expect(trigger).toHaveFocus()
  }
})

it("裡面的元件已經處理掉 Escape 時，對話框不跟著關閉", async () => {
  function Harness() {
    const [open, setOpen] = useState(true)
    return <Modal title="測試" open={open} onOpenChange={setOpen}>
      <input aria-label="型號" onKeyDown={(event) => event.preventDefault()} />
    </Modal>
  }
  render(<Harness />)
  screen.getByLabelText("型號").focus()

  await userEvent.keyboard("{Escape}")

  expect(screen.getByRole("dialog")).toBeInTheDocument()
})
