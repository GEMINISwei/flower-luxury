import "server-only"
export { default as SettingsPage, generateMetadata as generateSettingsMetadata } from "./page.server"
export {
  default as SystemSettingsPage,
  generateMetadata as generateSystemSettingsMetadata,
} from "./system-page.server"
