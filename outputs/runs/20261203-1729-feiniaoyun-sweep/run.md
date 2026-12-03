# 飞鸟云节点实测

- 讨论编号 `20261203-1729-feiniaoyun-sweep`，依据整理前提交 `15749b1`。
- 输入取自当时 Clash Verge 的飞鸟云订阅快照，47 条记录含 41 个代理与 6 条订阅提示。
- 连通扫描 17:29:41–17:30:18。美国出口复测 17:31:08–17:32:34，其余候选复测 17:31:28–17:33:36。时间为 Asia/Shanghai。
- 隔离 Mihomo 给每个节点分配独立入口。`curl` 逐节点测试 gstatic、OAuth `/token` 空 POST 和 Cloud Code `loadCodeAssist` 空 POST。
- 对首轮三项都通过的 10 个节点运行 `agy --print`，分别用 Neon Low 和 Hydrogen Low 生成固定回复 `OK`。对实际美国出口再跑一轮，并在每轮用同一 TLS 连接进行四次请求。定位综合 Cloudflare 与 IPinfo。
- 纳入 Agy 美国主备的条件为两轮真实生成、连通、实际美国出口和持续 TLS 均通过。通过的两个节点为 `美国10`、`日本15`。

## 逐节点结果

`curl35` 表示 TLS 连接失败。`DNS/503` 表示隔离环境未取得公网 A 记录，运行中的 Mihomo 节点探测也未通过。OAuth 400 和 Cloud Code 401 是空请求预期响应。`—` 表示该项未进入复测。

| 节点 | 首轮 HTTPS | OAuth | Cloud Code | 首轮地区 | 生成与 TLS 首次复测 | 美国出口第二次复测 |
| --- | --- | --- | --- | --- | --- | --- |
| 新加坡01 | curl35 | curl35 | curl35 | — | — | — |
| 台湾1家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾4家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾5家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾6家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾7家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 新加坡02 | 204 | 400 | 401 | SG | OK / OK / OK | — |
| 新加坡03 | 204 | 400 | 401 | SG | 超时 / OK / OK | — |
| 新加坡04 | curl35 | curl35 | curl35 | — | — | — |
| 新加坡06 | curl35 | curl35 | curl35 | — | — | — |
| 新加坡08 | curl35 | curl35 | curl35 | — | — | — |
| 新加坡10 | 204 | 400 | 401 | GB | 地区 400 / OK / OK | — |
| 美国03 | curl35 | curl35 | curl35 | — | — | — |
| 美国09 | 204 | 400 | 401 | US | OK / OK / OK | EOF / OK / OK |
| 美国10 | 204 | 400 | 401 | US | OK / OK / OK | OK / OK / OK |
| 日本01 | 204 | 400 | 401 | JP | OK / OK / OK | — |
| 日本07 | 204 | 400 | 401 | JP | OK / 地区 400 / OK | — |
| 日本08 | curl35 | curl35 | curl35 | — | — | — |
| 日本10 | 204 | 400 | 401 | JP | 地区 400 / OK / OK | — |
| 日本11 | 204 | 400 | 401 | JP | 地区 400 / OK / OK | — |
| 日本12 | curl35 | curl35 | curl35 | — | — | — |
| 日本13 | curl35 | curl35 | curl35 | — | — | — |
| 日本15 | 204 | 400 | 401 | US | OK / OK / OK | OK / OK / OK |
| 日本18 | curl35 | curl35 | curl35 | — | — | — |
| 台湾01家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾02家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾03家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾04家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾05家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾06家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾07家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 台湾08家宽 | curl35 | curl35 | curl35 | — | — | — |
| 台湾09家宽 | DNS/503 | DNS/503 | DNS/503 | — | — | — |
| 临时节点1 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点6 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点7 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点8 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点11 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点12 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点15 | curl35 | curl35 | curl35 | — | — | — |
| 临时节点16 | curl35 | curl35 | curl35 | — | — | — |

生成栏依次为 Neon Low、Hydrogen Low、持续 TLS。

[v6 方案](../../../version/双订阅分流-v6.yaml) · [本轮汇报](../../reports/20261203-1729-feiniaoyun-sweep.html)
