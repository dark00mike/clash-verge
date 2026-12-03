# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-03 18:31（Asia/Shanghai）。对应讨论 `20261203-1825-miaoz-restore`。
- 当前默认和本机运行方案为 [双订阅分流 v7](../version/双订阅分流-v7.yaml)，活动卡片显示 `双订阅分流-v7`。
- Antigravity 美国稳态主备为 `美国10` → 喵子 `🇺🇸 美国 🄳` → `🇺🇸 美国 🄼`。美国自动使用同一组候选。`日本15` 与喵子 `🇺🇸 美国 🄲` 仅供手动选择。已删除 `飞鸟云美国专线`。
- 喵子三节点和 `美国10` 都通过两轮 Neon Low、Hydrogen Low 与持续 TLS 检测。`🇺🇸 美国 🄲` 的现场 Cloud Code 健康检查超时，因此仅供手动选择。
- 隔离验证 8 个阶段全部通过。v7 生效后，线上 TUN 经 `美国10` 实际生成成功。
- 当前校验入口见 [README](../README.md)。证据见 [节点复测](../outputs/runs/20261203-1825-miaoz-restore/run.md)、[本轮汇报](../outputs/reports/20261203-1825-miaoz-restore.html)和 [讨论记录](discussion-log.md)。
