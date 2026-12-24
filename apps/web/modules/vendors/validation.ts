import { translate } from "@/shared/i18n/dictionary"
import type { Locale } from "@/shared/i18n/locale"
import { vendorMessages } from "./i18n"

export function validateVendor(values: { name: string }, locale: Locale) {
  const t = translate(vendorMessages, locale)
  const errors: Partial<Record<keyof typeof values, string>> = {}
  if (!values.name.trim()) errors.name = t("required")
  return errors
}
