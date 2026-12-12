# 当前项目状态

- 最近实测为 2026-12-12 10:58（Asia/Shanghai）。对应讨论 `20261212-1053-google-us`，运行方案沿用 `20261212-1039-v9`。
- 当前默认和本机运行方案为 [双订阅分流 v9](../version/双订阅分流-v9.yaml)。活动卡片名为 `双订阅分流-v9`，活动配置与仓库文件一致，内核有 7,547 条规则。
- `Antigravity` 持久选择为 `Antigravity 美国自动`。Agy、飞鸟云和喵子的自动组都已清除固定选择。Agy 仍含美国10、喵子美国 D 和美国 M，探测间隔为 60 秒，容差 150 毫秒。日本15 和美国 C 仅供 Agy 手选。
- Gemini、NotebookLM、Code Assist 的相关登录和模型接口共用 Agy。保留 YouTube、ChatGPT、普通代理和国内流量的业务分工。v9 以两套订阅分别做隔离验证，各通过 67 项检查。
- **最新美国节点实测。** 飞鸟云的美国01、美国06、美国07、美国08、美国11，以及喵子的美国 D 和美国 C，两轮均使用确认的美国出口，且 Neon Low 两次回复 OK。 当前 v9 的美国自动组中，只有喵子美国 D 两轮通过。飞鸟云美国10 和喵子美国 M 首轮均被 Google 拒绝。喵子美国 C 仅供手选，补测成功但较慢。其余 5 条通过的飞鸟云线路尚未列入 Agy 选项。 测试未改动配置。详见 [逐节点记录](../outputs/runs/20261212-1053-google-us/run.md)和 [本轮汇报](../outputs/reports/20261212-1053-google-us.html)。
- 本机只读记录服务 `clash-routing-monitor.service` 已启用。查看事件、服务状态及停用方式见 [README](../README.md#本机故障记录)。另见 [验证记录](../outputs/runs/20261212-1039-v9/run.md)、[离线汇报](../outputs/reports/20261212-1039-v9.html)及 [讨论记录](discussion-log.md)。
