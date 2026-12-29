# relay-init-gateway CHANGELOG

## 2026-12-29 public 前整理

- README 補結構圖（core/shared/app 分層對照）、模組職責表、快速開始、文件索引；LICENSE proprietary 佔位提醒（授權待 owner 決定）
- secret 掃描（工作樹 + git history）：無真實密碼/token/私鑰，命中皆範例/測試佔位值
- transport 洩漏檢查：公開面（README/plugin/demo）維持中性用語；技術文件與程式碼內部實作細節屬內部文件，public 前由 owner 決定揭露範圍

## v0.1.0-poc（2026-12-24）

- 2026-12-24：Git 工作規則 docs/git-workflow.md（動手前 fetch/pull --rebase 同步、不開分支、禁止 force push）

- 2026-12-24：第一代 demo 定版（工作線 D）：config/init-brokers.gen1.json（初始 broker.emqx.io + 備援清單）、gateway.env.example、relay_init_gateway/config.py（單一職責載入/驗證，拒明文與明文密語）、scripts/healthcheck_init.py（實測初始 791ms/往返 151ms、備援 CN 664ms/151ms OK；HiveMQ/Mosquitto TLS 握手逾時）、docs/gen1-public-init.md（升級自架觸發條件）、docs/market-api-interface.md（dispatch/ack/completed/tamper 事件）、tests/test_config.py

- 2026-12-24：連結 PRODUCTION-PLAN 主副本（relay-market-api docs/PRODUCTION-PLAN.md），不複製內容

- 2026-12-24：README History 章節 + docs/CHANGELOG.md；修正狀態敘述，docs 索引補公開 broker 實測文件
- 2026-12-24：補齊 .gitignore、LICENSE 佔位、SECURITY.md、CI workflow、版本 badge（`e080d44`）
- 2026-12-24：PoC 拆分進 repo：init_gateway、cover_traffic、dynsec、公開 broker 模板與實測 script/docs（`9874ca3`）
- 2026-12-24：初始骨架：README + docs/architecture.md（`0c49d4c`）

> 本 repo 全程 private；授權方式待定（見 LICENSE 佔位）。
