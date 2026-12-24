# 公開免費 MQTT broker 當 init broker 實測（2026-12-24）

> 警告：公開 broker 是匿名共享服務，**無 ACL、無 SLA、任何人可訂閱**，
> 只適合測試。正式環境禁用。所有測試 body 皆 sealed
> （ChaCha20-Poly1305 一次性金鑰），不含真實憑證；topic 為隨機不可猜。
> 這也驗證了設計前提：init broker 上只能跑 sealed + 平台簽章的訊息，
> topic 保密靠不可猜、內容保密靠 sealed，broker 本身不可信。

測試 script：`scripts/test_public_init_brokers.py`
（MQTT5、TLS 8883 優先、失敗才試 1883 並標明、QoS1、隨機 topic、
sealed body 往返、retained 行為、wildcard 訂閱是否被拒）

## 結果（本機網路，2026-12-24 12:11–12:20 CST）

| broker | 結果 | 連線 | QoS1 往返 | retained | wildcard 訂閱 |
|---|---|---|---|---|---|
| broker.emqx.io:8883 TLS | ✅ OK | 5211ms（首測）/ 631ms（切換測試） | 177ms / 37–109ms | 未送達（見下） | 接受（rc=1） |
| broker-cn.emqx.io:8883 TLS | ✅ OK | 4754ms / 637ms | 175ms / 109ms | 未送達 | 接受（rc=1） |
| broker.hivemq.com | ❌ 8883 TLS 與 1883 皆連線逾時（12s） | — | — | — | — |
| test.mosquitto.org | ⚠️ TLS 8883 逾時；明文 1883 連線成功（MQTT5 326ms、3.1.1 346ms，複測） | 326ms（明文） | 未測（首測逾時） | — | — |
| mqtt.eclipseprojects.io | ❌ 逾時/連線中斷 | — | — | — | — |
| broker.connectmq.com | ❌ 逾時/連線中斷 | — | — | — | — |

注意：本機 DNS 為代理解析（198.18.x.x），四台失敗可能是本網路出口
限制，不等於 broker 本身停服；換網路應重測。EMQX 兩台 TLS 憑證指紋
相同（wildcard 憑證）：`e01002d4…171451`（完整值見模板檔）。

觀察：
- EMQX 公開 broker **retained 訊息未送達**新訂閱者（兩台皆然）：
  媒合訊息不能依賴 retained，雙方必須同時在線或靠重送（§18.9）。
- wildcard 訂閱在自己隨機前綴下被接受：公開 broker 無 ACL，
  竊聽防護只能靠不可猜 topic + sealed body，符合 §18.5/§18.6 設計。
- 連線延遲變異大（0.36–5.2s）：公開 broker 無 SLA 的實證。

## §18.14 測試配置與備援切換實測

模板：`templates/init-brokers.public-test.json`
（名稱/host/port/transport/TLS 指紋/topic 前綴/優先序/效期/來源，
不含密語明文，全部標記 `public-test`；初始 = broker.emqx.io，
備援依序 broker-cn.emqx.io、broker.hivemq.com、test.mosquitto.org、
mqtt.eclipseprojects.io、broker.connectmq.com）

切換測試 script：`scripts/test_init_broker_failover.py`，實測通過：

1. 模板匯入驗證（6 筆）+ 匯出不含密語 ✅
2. 連初始 broker.emqx.io:8883 TLS（631ms）✅
3. 商城經初始 broker 下發 sealed 備援 offer，竊聽只見密文；
   SDK 驗平台簽章/收件人綁定/效期/attempt ✅
4. 備援 TLS 指紋釘選驗證 ✅
5. 切到備援 broker-cn.emqx.io（連線 637ms、往返 109ms）✅
6. 模擬備援失敗（達門檻）→ 恢復初始 broker.emqx.io
   （連線 359ms、往返 37ms），attempt 遞增換新 topic/密語 ✅

未驗證：四台失敗 broker 在其他網路的可用性、WSS transport
（HiveMQ 8884/mqtt、EMQX 8084/mqtt、Mosquitto 8081）、
長時間在線穩定性與訊息遺失率。
