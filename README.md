# Flower Luxury

Flower Luxury 是供精品團隊使用的商品與交易管理系統，讓店長與員工在同一個地方整理商品、照片、廠商報價與成交記錄。
從商品建檔、詢價比較到成交與退回，每件商品都有可追溯的操作歷程，方便團隊掌握目前狀態與過去交易。

團隊共用品牌、廠商、商品與交易資料，方便接手與協作。不提供不同店家之間的資料隔離。

## 功能

正在從舊版移植到這份骨架，「待移植」的還不能用。

| 功能 | 可以做什麼 | 狀態 |
|---|---|---|
| 帳號與權限 | 登入、使用者管理、角色權限、個人設定 | 可用 |
| 介面 | 繁體中文與英文；電腦與手機版面 | 可用 |
| 店長註冊 | 以店長管理的註冊碼自行註冊店長帳號 | 待移植 |
| 品牌與廠商 | 維護團隊共用名單，廠商分臺灣與中國 | 待移植 |
| 商品管理 | 名稱、品牌、分類、成本、序號、顏色與年份，固定的商品編號（SKU），搜尋與篩選 | 待移植 |
| 商品照片 | 上傳與預覽、設定主圖、下載原始照片 | 待移植 |
| 詢價與成交 | 保存各廠商的報價與匯率，成交時留下當時的廠商、報價、匯率、成本與利潤；可退回再成交 | 待移植 |
| 操作歷程 | 商品建立、成交與退回的操作人與時間 | 待移植 |
| LINE 收件 | 從 LINE 群組收集商品訊息與照片，整理成商品暫存供審核 | 待移植 |
| AI 預填 | 依收到的文字預填商品暫存的欄位 | 待移植 |

## 快速開始

需要 Docker（Compose v2.24 以上）、`make`、`python3`（3.9 以上）、`uv`（0.13 以上）與 Node（版本見
[`apps/web/.nvmrc`](apps/web/.nvmrc)）。

```bash
make init dev   # 產生 .env（金鑰自動產生）、安裝相依
make start      # 啟動整套服務，第一次會建置映像檔
make db superuser   # 建立第一個超級管理者
```

打開 `http://localhost:<SYSTEM_PORT>`（`.env` 的值，預設 3000）。其餘指令見 `make help`。

## 架構

```text
app（組裝層） → modules（一個功能一個模組） → shared（平台能力）
```

```mermaid
flowchart LR
    B["瀏覽器"] --> H["主機的 reverse proxy"]
    H --> N["nginx"]
    N --> W["web · Next.js"]
    W -->|"compose 內網"| A["api · FastAPI"]
    A --> P[("PostgreSQL")]
    K["worker"] --> P
    G["migrate"] -.->|"成功才啟動 api 與 worker"| A
```

瀏覽器只碰得到 web；資料存取一律經過 Next 的伺服器端。依賴方向與模組邊界由工具檢查，違反就是 CI 紅燈。

## 文件

| | |
|---|---|
| [`AGENTS.md`](AGENTS.md) | 給 AI agent 的規則（Claude 與 Codex 共用） |
| [`docs/foundation/architecture.md`](docs/foundation/architecture.md) | 分層、模組介面、前後台、契約、每個請求經過什麼 |
| [`docs/foundation/development.md`](docs/foundation/development.md) | 開發環境、指令、程式碼風格 |
| [`docs/foundation/testing.md`](docs/foundation/testing.md) | 測試策略、驗收條件、改程式不改測試 |
| [`docs/foundation/workflow.md`](docs/foundation/workflow.md) | 開發流程、提交與 CI、相依升級 |
| [`docs/foundation/operations.md`](docs/foundation/operations.md) | 部署、發版、備份與還原、出問題怎麼查 |
| [`docs/foundation/new-module.md`](docs/foundation/new-module.md) | 新增一個功能模組 |
| [`docs/foundation/permissions.md`](docs/foundation/permissions.md) | 新增權限、怎麼切權限 |
| [`docs/foundation/migrations.md`](docs/foundation/migrations.md) | 改資料表、初始資料 |
| [`docs/foundation/jobs.md`](docs/foundation/jobs.md) | 背景任務與排程 |
| [`docs/foundation/hooks-and-skills.md`](docs/foundation/hooks-and-skills.md) | agent 的 hooks 與 skills |
| [`docs/foundation/decisions.md`](docs/foundation/decisions.md) | 刻意不採用主流做法的地方與理由 |
| [`docs/project/`](docs/project/README.md) | 用這份骨架建立的專案自己的文件與決定 |
