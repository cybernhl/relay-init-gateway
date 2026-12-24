# relay-init-gateway

[![CI](https://github.com/cybernhl/relay-init-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/cybernhl/relay-init-gateway/actions/workflows/ci.yml)

Version: `v0.1.0-poc`（PoC 階段，介面可能變更）

Init gateway — bootstrap signaling, signed match dispatch, backup init failover, ack/completion and tamper-report intake.

Init Gateway：bootstrap 信令、簽章媒合下發、備援切換、ack/完成/竄改回報接收

## 職責

信令閘道：初始/備援入口連線管理、簽章媒合下發、ack/完成/竄改回報接收、心跳在線、斷線重連與暫停計時事件。與商城後端以內部 API/事件溝通。

## 與其他 repo 的關係

| Repo | 職責 |
|---|---|
| relay-market-web | 商城前端 |
| relay-market-api | 商城後端 |
| relay-init-gateway | 信令閘道 |
| relay-sdk-core | SDK 共用核心（私有） |
| relay-sdk-server | 加工端 SDK |
| relay-sdk-client | 執行端 SDK |

## 狀態

PoC 已拆分進本 repo（`v0.1.0-poc`），機制經本地 PoC 與 smoke test 驗證；尚未發布正式版，介面可能變更。

## 文件

見 [docs/](docs/README.md)。

## PoC 程式碼

`relay_init_gateway/`：init_gateway（信令下發/ack/完成/竄改回報/備援切換）、cover_traffic（掩護流量）、dynsec（broker 動態帳號）。公開 broker 實測見 [docs/public-init-brokers.md](docs/public-init-brokers.md)，模板在 `templates/`。測試：`python3 tests/test_smoke.py`。

第一代 demo 定版：公開免費 init broker 設定 `config/init-brokers.gen1.json` + 環境變數範例 `config/gateway.env.example`，健康檢查 `scripts/healthcheck_init.py`；見 [docs/gen1-public-init.md](docs/gen1-public-init.md) 與 [docs/market-api-interface.md](docs/market-api-interface.md)（與 market-api Workers 版介面）。模組單一職責：config 載入/驗證、健康檢查、介面文件各自獨立。

> PoC 轉正式規劃：[PRODUCTION-PLAN（relay-market-api 主副本）](https://github.com/cybernhl/relay-market-api/blob/main/docs/PRODUCTION-PLAN.md)，本 repo 不複製內容。

> Git 規則：動手前先 fetch / pull --rebase 同步、不開分支、不 force push，見 [docs/git-workflow.md](docs/git-workflow.md)。

## History / 變更歷史

| 日期 | 版本 | 變更 |
|---|---|---|
| 2026-12-24 | v0.1.0-poc | 初始骨架：README + docs/architecture.md（`0c49d4c`） |
| 2026-12-24 | v0.1.0-poc | PoC 拆分進 repo：init_gateway、cover_traffic、dynsec、公開 broker 模板與實測 script/docs（`9874ca3`） |
| 2026-12-24 | v0.1.0-poc | 補齊 .gitignore、LICENSE 佔位、SECURITY.md、CI workflow、版本 badge（`e080d44`） |
| 2026-12-24 | v0.1.0-poc | README History 章節 + docs/CHANGELOG.md；修正狀態敘述，docs 索引補公開 broker 實測文件 |
| 2026-12-24 | v0.1.0-poc | README/docs 連結 PRODUCTION-PLAN 主副本（relay-market-api） |
| 2026-12-24 | v0.1.0-poc | 第一代 demo 定版：公開免費 init 設定/備援清單、config loader、健康檢查腳本（實測 EMQX 兩台 OK）、market-api Workers 介面文件、升級自架觸發條件 |

| 2026-12-24 | v0.1.0-poc | Git 工作規則：fetch/pull 先行、不開分支（docs/git-workflow.md） |

完整紀錄見 [docs/CHANGELOG.md](docs/CHANGELOG.md)。
