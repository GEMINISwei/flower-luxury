import "server-only"
import { requirePermission } from "@/modules/auth/public.server"
import { getBrandOptions } from "@/modules/brands/public.server"
import { getT } from "@/shared/i18n/locale.server"
import { ErrorState, FormPageShell, Surface } from "@/shared/ui"
import { productMessages } from "./i18n"
import { PRODUCTS_PATH } from "./manifest"
import styles from "./ui/catalog.module.css"
import ProductForm from "./ui/ProductForm"

export async function generateMetadata() {
  return { title: (await getT(productMessages))("create") }
}

export default async function NewProductPage() {
  const t = await getT(productMessages)
  await requirePermission("products:write")
  const brands = await getBrandOptions()

  return (
    <FormPageShell
      title={t("create")}
      subtitle={t("createSubtitle")}
      backHref={PRODUCTS_PATH}
      backLabel={t("back")}
    >
      {brands.ok
        ? (
          <Surface className={`${styles.card} ${styles.formCard}`}>
            <ProductForm brands={brands.data.items} />
          </Surface>
        )
        : <ErrorState>{t("failed")}</ErrorState>}
    </FormPageShell>
  )
}
