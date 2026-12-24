# relay-init-gateway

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

PoC 規劃中：機制已在本地 PoC 驗證，本 repo 為正式拆分骨架，尚未發布。

## 文件

見 [docs/](docs/README.md)。
