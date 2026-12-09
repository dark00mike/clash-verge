# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-09 10:40（Asia/Shanghai）。对应讨论 `20261209-1040-remove-agy-stable-group`。
- 当前默认和本机运行方案为 [双订阅分流 v8](../version/双订阅分流-v8.yaml)，活动卡片显示 `双订阅分流-v8`。
- 已从方案及本机运行内核删除 `Antigravity 美国稳态主备` 策略组。`Antigravity` 默认指向 `Antigravity 美国自动`（候选 `美国10`、喵子 `🇺🇸 美国 🄳`、`🇺🇸 美国 🄼`），手动选项保留 `美国10`、`日本15` 与喵子 `🇺🇸 美国 🄼`、`🇺🇸 美国 🄳`、`🇺🇸 美国 🄲`；本机当前手动保留选中 `🇺🇸 美国 🄳`。
- `verge-mihomo -t`（仓库、本机数据目录及 Clash Verge 全合并模拟）与隔离验证 8 个阶段全部通过；本机 Clash Verge 已重载生效（`session generation 52`），线上 TUN 经 `agy-node` 实测出口 `179.255.150.157`（US / LAX）。
- 当前校验入口见 [README](../README.md)。证据见 [本轮汇报](../outputs/reports/20261209-1040-remove-agy-stable-group.html)和 [讨论记录](discussion-log.md)。
