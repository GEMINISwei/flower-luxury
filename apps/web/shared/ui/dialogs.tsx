"use client"

import type { FormEvent, ReactNode } from "react"
import { useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"
import { useT } from "@/shared/i18n/context"
import { FOCUSABLE_SELECTOR, ICON_SIZE } from "./internals"
import styles from "./styles/primitives.module.css"
import { uiMessages } from "./i18n"
import { Button } from "./primitives"

type ModalProps = {
  title?: string
  open: boolean
  children?: ReactNode
  width?: number
  onOpenChange?: (open: boolean) => void
}

export function Modal({ open, ...props }: ModalProps) {
  return open ? <OpenModal {...props} /> : null
}

function OpenModal({ title, children, width, onOpenChange }: Omit<ModalProps, "open">) {
  const t = useT(uiMessages)
  const onOpenChangeRef = useRef(onOpenChange)
  const dialogRef = useRef<HTMLElement>(null)
  const initialFocus = useRef<HTMLElement>(null)
  // 開啟前的焦點 (通常是觸發的按鈕), 關閉時還回去: 只用鍵盤的人才回得到原本那一列。
  // 要在第一次 render 就記下: 等到 effect 時, 裡面的 autoFocus 欄位已經把焦點拿走了。
  const [previousFocus] = useState(() =>
    document.activeElement instanceof HTMLElement ? document.activeElement : null)

  useEffect(() => { onOpenChangeRef.current = onOpenChange }, [onOpenChange])
  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      // 裡面的元件 (例如自動完成的清單) 已經用掉這一下按鍵。
      if (event.defaultPrevented) return
      if (event.key === "Escape" && !isComposing(event)) onOpenChangeRef.current?.(false)
      if (event.key === "Tab" && dialogRef.current) keepTabInside(dialogRef.current, event)
    }
    document.addEventListener("keydown", handleKeyDown)
    return () => document.removeEventListener("keydown", handleKeyDown)
  }, [])
  useEffect(() => {
    const node = dialogRef.current
    if (node) {
      const active = document.activeElement
      if (active instanceof HTMLElement && node.contains(active)) initialFocus.current = active
      else {
        // Strict Mode 會重跑 effect: 清理還原焦點之後, 要回到第一次選到的欄位。
        const target = initialFocus.current ?? node.querySelector<HTMLElement>("[autofocus]") ?? node
        target.focus({ preventScroll: true })
      }
    }
    return () => {
      if (previousFocus?.isConnected) previousFocus.focus({ preventScroll: true })
    }
  }, [previousFocus])

  // 掛到 body: 外層只要有 `transform`／`filter`／`backdrop-filter` (例如手機版標題列的毛玻璃),
  // 遮罩的 `position: fixed` 就會改以那一層為範圍, 只蓋住那一小塊而且點外面關不掉。
  // 開著的 Modal 都是使用者操作後才出現, 不會在 server 端渲染, 所以可以直接用 document。
  return createPortal(
    <div className={styles.overlay} role="presentation" onMouseDown={() => onOpenChange?.(false)}>
      <section
        ref={dialogRef}
        tabIndex={-1}
        className={styles.modal}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        style={{ width: width ? `min(100%, ${width}px)` : undefined }}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className={styles.modalHeader}>
          <h2 className={styles.modalTitle}>{title}</h2>
          <button type="button" className={styles.modalClose} aria-label={t("close")} onClick={() => onOpenChange?.(false)}>
            <X size={ICON_SIZE.sm} aria-hidden="true" />
          </button>
        </div>
        <div className={styles.modalBody}>{children}</div>
      </section>
    </div>,
    document.body,
  )
}

/**
 * 這一下按鍵是給輸入法的 (例如注音按 Escape 取消選字)。Safari 先結束組字才送出 keydown,
 * `isComposing` 已經是 false, 只剩 `keyCode` 229 看得出來。
 */
function isComposing(event: KeyboardEvent) {
  return event.isComposing || event.keyCode === 229
}

/** `aria-modal` 的對話框: Tab 在最後一個 (Shift+Tab 在第一個) 可聚焦元素時繞回另一端, 不跑到背景。 */
function keepTabInside(container: HTMLElement, event: KeyboardEvent) {
  const focusable = [...container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)]
    .filter((element) => element.tabIndex >= 0 && !element.closest("[hidden], [inert]"))
  // 標題列的關閉按鈕一定在, 所以至少有一個可聚焦元素。
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  const active = document.activeElement
  const outside = active === container || !container.contains(active)
  if (event.shiftKey && (outside || active === first)) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && (outside || active === last)) {
    event.preventDefault()
    first.focus()
  }
}

type FormDialogProps = {
  title: string
  open: boolean
  isPending: boolean
  submitText: string
  pendingText?: string
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  children: ReactNode
}

export function FormDialog({
  title,
  open,
  isPending,
  submitText,
  pendingText,
  onClose,
  onSubmit,
  children,
}: FormDialogProps) {
  const t = useT(uiMessages)
  return (
    <Modal title={title} open={open} onOpenChange={(next) => { if (!next) onClose() }}>
      {/* 不跑原生驗證: 它的提示跟著瀏覽器語系而不是應用語系, 錯誤由各對話框標在欄位上。 */}
      <form className={styles.dialogForm} onSubmit={onSubmit} noValidate>
        {children}
        <div className={styles.dialogFormActions}>
          <Button variant="outlined" disabled={isPending} onClick={onClose}>{t("cancel")}</Button>
          <Button type="submit" disabled={isPending}>{isPending ? pendingText ?? t("pending") : submitText}</Button>
        </div>
      </form>
    </Modal>
  )
}
