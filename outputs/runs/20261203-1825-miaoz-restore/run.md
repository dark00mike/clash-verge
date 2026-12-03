# 喵子美国节点恢复复测

- 讨论编号 `20261203-1825-miaoz-restore`，依据整理前提交 `30e4573`。
- 输入为本机 Clash Verge 当前喵子、飞鸟云订阅快照。用户确认已为喵子充值。
- 两轮从 18:26:06 到 18:29:26，时间为 Asia/Shanghai。
- 隔离 Mihomo 逐节点绑定测试入口。以 `curl` 检查 HTTPS、OAuth `/token` 空 POST 和 Cloud Code `loadCodeAssist` 空 POST，通过后分别用 `agy --print` 请求 Neon Low 和 Hydrogen Low 返回固定短句。每轮同一 TLS 连接发五次 Cloud Code HEAD。
- 使用运行中 Mihomo 的节点探测接口，在 4.5 秒内独立复核 OAuth 与 Cloud Code。地区通过 Cloudflare、IPinfo 交叉检查。

| 节点 | 地区 | 第 1 轮生成与 TLS | 第 2 轮生成与 TLS | 现场 OAuth 探测 | 现场 Cloud Code 探测 | 归入 |
| --- | --- | --- | --- | --- | --- | --- |
| 美国10 | 美国 | 通过 | 通过 | 192 ms | 191 ms | 美国稳态主备、美国自动及手选 |
| 🇺🇸 美国 🄳 | 美国 | 通过 | 通过 | 518 ms | 148 ms | 美国稳态主备、美国自动及手选 |
| 🇺🇸 美国 🄼 | 美国 | 通过 | 通过 | 279 ms | 240 ms | 美国稳态主备、美国自动及手选 |
| 🇺🇸 美国 🄲 | 美国 | 通过 | 通过 | 171 ms | 4.5 秒超时 | 手选 |

现场毫秒数来自独立 HEAD 健康检查。两轮生成探测中的 OAuth 400、Cloud Code 401 对应空请求的预期响应。

[v7 方案](../../../version/双订阅分流-v7.yaml) · [本轮汇报](../../reports/20261203-1825-miaoz-restore.html)
