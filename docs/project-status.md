# 当前项目状态

- 最近更新为 2026-12-12 11:14（Asia/Shanghai）。对应讨论 `20261212-1111-v10`。默认方案为 [双订阅分流 v10](../version/双订阅分流-v10.yaml)。本机活动卡片显示 `双订阅分流-v10`，配置与仓库文件一致。
- `Antigravity` 已保存为 `Antigravity 美国自动`。自动组无固定选择，精确包含飞鸟云 `美国11`、`美国08`、`美国01`、`美国06`、`美国07` 及喵子 `🇺🇸 美国 🄳`。美国01-hy2 不在组内。喵子美国 C、美国 M、飞鸟云美国10 和日本15 只供 Agy 手选。
- Cloud Code 检查周期为 60 秒，切换容差为 150 毫秒。六个候选通过上线后的两轮探测。11:12 本机 TUN 实测经过美国自动选中的美国11，Neon Low 返回 `OK`。已使用本机订阅副本完成隔离校验，69 项通过。
- 继续使用 v9 的 7,546 条分流规则，另有一条客户端 Ubuntu 直连规则。Antigravity、Gemini 和 NotebookLM 仍共用 Agy。只读记录服务 `clash-routing-monitor.service` 运行中，操作方法见 [README](../README.md#本机故障记录)。
- 本次的 [验证记录](../outputs/runs/20261212-1111-v10/run.md)、[离线汇报](../outputs/reports/20261212-1111-v10.html)和 [讨论记录](discussion-log.md)已关联。候选来自 [美国节点实测](../outputs/runs/20261212-1053-google-us/run.md)。测速无法保证 Google 后续每次生成都接受同一出口。
