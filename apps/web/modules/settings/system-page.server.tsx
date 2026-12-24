import "server-only"
import { api, call } from "@/shared/api/client.server"
import { getT } from "@/shared/i18n/locale.server"
import { settingsMessages } from "./i18n"
import SystemSettingsView from "./ui/SystemSettingsView"

export async function generateMetadata() {
  return { title: (await getT(settingsMessages))("systemPageTitle") }
}

export default async function SystemSettingsPage() {
  const [info, t] = await Promise.all([
    call(api.GET("/api/system/info")),
    getT(settingsMessages),
  ])
  return <SystemSettingsView version={info.ok ? info.data.version : t("versionUnavailable")} />
}
