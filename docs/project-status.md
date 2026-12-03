# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-03 17:43（Asia/Shanghai）。对应讨论 `20261203-1729-feiniaoyun-sweep`。
- 当前默认和本机运行方案为 [双订阅分流 v6](../version/双订阅分流-v6.yaml)，活动卡片显示 `双订阅分流-v6`。Antigravity 主用飞鸟云 `美国10`，备援 `日本15`。
- 飞鸟云 41 个实际节点完成首轮扫描，10 个通过三项连通检查，其后均进行了真实生成测试。`美国10` 和 `日本15` 在实际美国出口复测中两轮均通过。`美国09` 第二轮 Neon Low 生成出现 EOF。
- 本机 TUN 的 Neon Low 和本地代理的 Hydrogen Low 经 `美国10` 实际生成成功。隔离测试模拟主用不可用时，Mihomo 选中 `日本15`。
- 最终隔离复跑的 8 个阶段全通过。
- 当前校验入口见 [README](../README.md)。完整结果见 [节点实测](../outputs/runs/20261203-1729-feiniaoyun-sweep/run.md)和 [本轮汇报](../outputs/reports/20261203-1729-feiniaoyun-sweep.html)。历史决定见 [讨论记录](discussion-log.md)。
