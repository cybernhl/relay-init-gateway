# Init Gateway ↔ market-api（Workers 版）介面

原則：market-api 不碰 MQTT；gateway 不碰訂單/帳本。兩邊以內部
HTTPS API + 事件溝通，`Authorization: Bearer <RELAY_GATEWAY_INTERNAL_TOKEN>`，
所有事件帶 `event_id`（冪等鍵）與 `ts`（epoch ms），接收端以
`event_id` 去重，逾時/重送由訂單狀態機裁決。

## market-api → gateway（命令）

### POST /internal/gateway/dispatch
下發 sealed 媒合訊息到 topic1（SPEC §18.6）。
```json
{"event_id":"evt_...","order_id":"ord_...","attempt":1,
 "topic":"relay/topic1/<random>","sealed_match":{...},
 "expires_at":1735000000000}
```
回應 `202 {"accepted":true}`；gateway 只負責發布，不保證對方收到，
ack 逾時由 market-api 觸發重送（新 attempt/topic/密語）或作廢退款。

### POST /internal/gateway/issue-backup-init
下發簽章備援 init offer（SPEC §18.10/§18.11），recipients 含
peer_id/role/enc_pub，gateway sealed 後經初始 init 私有 topic 送出。

### POST /internal/gateway/resend
作廢舊 topic/密語，以新 attempt 重新 dispatch（冷卻 60s、最多 3 次
由 market-api 計數，gateway 只執行）。

### GET /internal/gateway/presence
回傳 peer_id → 最後心跳時間，供上架呈現/賣家在線判斷。

### GET /internal/gateway/health
回傳各 init broker 連線狀態與最近健康檢查結果
（`scripts/healthcheck_init.py` 同格式）。

## gateway → market-api（事件 webhook）

### POST /internal/events/ack
雙方 ack（身分簽章 + 媒合訊息 hash 已由 gateway 轉交，驗證在 market-api）。
```json
{"event_id":"evt_...","type":"ack","order_id":"ord_...","attempt":1,
 "peer_id":"...","role":"buyer|seller","match_hash":"...","ts":0}
```

### POST /internal/events/completed
交握完成回報（簽章綁訂單 + 交握 transcript hash）。雙方都到齊
market-api 才轉 `MATCH_COMPLETED`；單方逾時作廢退款。

### POST /internal/events/tamper
竄改/驗證失敗回報（SPEC §18.12）：failure_type、內容 hash、SDK 版本、
order/attempt、裝置簽章。market-api 累計風險標記（≥3 降額、≥5 停權凍結）。

### POST /internal/events/presence
心跳/在線變化；gateway 斷線時另送 `gateway_disconnected`，
market-api 暫停媒合計時，重連送 `gateway_reconnected` 恢復。

## 失敗語意

- webhook 非 2xx：gateway 指數退避重試，事件不丟棄（本地佇列）
- 命令重複送達：以 `event_id` 冪等，dispatch 重複不重發舊 attempt
- gateway 重啟：訂單狀態在 market-api，gateway 重新訂閱後靠
  ack/report 重放與 market-api 狀態恢復，不依賴記憶體
