# Gateway 架構規劃

- dispatch_match / issue_backup_init 簽章下發
- on_ack / on_completed / on_tamper_report 事件
- 備援切換防抖、attempt 遞增換新參數
- 掩護流量與偽裝格式（可選，預設關）

狀態：規劃中，依 PoC 驗證結果逐步落實。
