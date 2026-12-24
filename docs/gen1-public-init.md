# 第一代 demo：公開免費 init broker 定版（2026-12-24）

決策：媒合基礎設施第一代 demo 先用公開免費 broker 當 init broker，
不自架。正式收費前依觸發條件升級。

## 定版設定

- 設定檔：`config/init-brokers.gen1.json`（loader：`relay_init_gateway/config.py`，
  環境變數覆寫見 `config/gateway.env.example`）
- 初始：`broker.emqx.io:8883` TLS、匿名、MQTT5
- 備援依序：`broker-cn.emqx.io`（實測 OK）→ `broker.hivemq.com` →
  `test.mosquitto.org`（後兩者 2026-12-24 本機網路未通，啟用前健康檢查須通過）
- 健康檢查：`scripts/healthcheck_init.py`（TLS 連線 + QoS1 往返，JSON 輸出，
  初始 broker 通過 exit 0）

## 安全前提（公開 broker 可接受的條件，config loader 強制驗證）

1. 訊息一律 sealed（AEAD）+ 平台 Ed25519 簽章，broker 只見密文
2. topic 隨機不可猜（每 attempt 新 topic/密語，舊的作廢）
3. 只用 TLS，禁用明文 1883
4. 不依賴 retained（EMQX 公開 broker retained 未送達新訂閱者，已實測）；
   雙方同時在線或靠重送（60s 冷卻、最多 3 次）
5. 設定檔禁止明文密語/密碼（loader 掃描拒絕）
6. 偽裝層/cover traffic 預設關，demo 需要時以環境變數開啟

## 已知限制

- 無 ACL：任何人可訂閱 wildcard，防護全靠不可猜 topic + sealed
- 無 SLA：連線延遲 0.36–5.2s 變異、TLS 握手偶爾逾時需重試（connect_retries=3）
- 媒合逾時作廢退款是最終防線（120s），公開 broker 故障不造成資金損失

## 升級自架觸發條件（任一成立即升級）

1. 開始收真錢 / 正式試營運
2. 媒合逾時率連續 7 天 > 5%（以 gateway 指標為準）
3. 需要 ACL、稽核日誌或連線身分綁定（風控/爭議處理要求）
4. 公開 broker 政策變更、限流或停服
5. 同時在線媒合量使公開 broker 訊息遺失/延遲不可接受

升級目標：自架 Mosquitto dynsec（default deny、每 match 短效帳號）或
EMQX Cloud 專用 deployment；SDK 內建初始 init 以簽章備援下發切換，
使用者無感（SPEC §18.10/§18.11 已實作驗證）。
