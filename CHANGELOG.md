# 變更紀錄

版本對應 `apps/api/app/version.py` 的 `APP_VERSION`。
格式參考 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)。
行為有變就在 `[Unreleased]` 留一筆；發版用 `make release <版號>`，不要手動改版號。

## [Unreleased]

### Added

- 品牌與廠商：維護共用名單，被引用或詢價過的刪除時改為停用；查看與修改分成兩個權限。

### Changed

- 套用 Flower 的品牌外觀：米色淺色主題、Logo、favicon 與 PWA 圖示；登入頁與側欄顯示 Logo，登入頁標題改為系統名稱。
- 手機底部導覽最多顯示三個功能，其餘與帳號操作收進「更多」。
- 設定拆成「用戶設定」（暱稱、密碼）與「系統設定」（語言、版本）兩頁。
- 側欄與「更多」顯示登入者的角色名稱，沒有角色時顯示「未指派角色」。
- 頁首的操作改為圖示按鈕，超過三個時收進選單。

## [0.0.0]

- 專案初始化：FastAPI + Next.js 全端骨架，含登入、使用者與角色權限、背景任務與排程、中英雙語。
