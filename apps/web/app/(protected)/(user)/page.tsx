import { redirect } from "next/navigation"
import { getCurrentUser } from "@/modules/auth/public.server"
import { navRoutes } from "@/config/routes"
import { Container, PageHeader } from "@/shared/ui"
import { getT } from "@/shared/i18n/locale.server"
import { appMessages } from "@/config/i18n"

export async function generateMetadata() {
  return { title: (await getT(appMessages))("homeTitle") }
}

/** 直接到第一個有權限的頁面; 前台一個都沒有時才顯示這一頁。 */
export default async function HomePage() {
  const user = await getCurrentUser()
  const first = navRoutes("user", user?.permissions ?? [])[0]
  if (first) redirect(first.path)

  const t = await getT(appMessages)

  return (
    <Container size="lg" padded>
      <PageHeader
        title={t("homeHeading")}
        subtitle={t("homeSubtitle")}
      />
    </Container>
  )
}
