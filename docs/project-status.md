# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-02 11:15（Asia/Shanghai）。对应讨论 `20261202-1115-profile-name`。
- 当前默认和本机运行方案为 [双订阅分流 v5](../version/双订阅分流-v5.yaml)。Antigravity 只使用 `🇺🇸 美国 🄼`。Clash Verge 的活动订阅卡片显示 `双订阅分流-v5`。
- 使用同一登录态和固定短句对照生成。`美国06` 在 Gemini 4 Neon Low 返回地区 400，`美国02` 在 Neon Low 和 Hydrogen Low 均返回地区 400。`美国01` 和 `美国04` 在重复测试中也间歇返回地区 400。`🇺🇸 美国 🄼` 在两个模型的重复测试中均通过。
- 本机 TUN 和本地代理的 Neon Low、Hydrogen Low 生成测试均得到 `OK`，新连接确认经过 `🇺🇸 美国 🄼`。
- 隔离验证 8 个阶段全部通过，包括 Hydrogen Low 真实生成、持久 TLS 和 YouTube 分流。
- 验证脚本可用 `--generation-model` 发一次真实请求，并核对请求经过隔离 Antigravity 路由。入口和订阅说明见 [README](../README.md)。
- 排查证据见 [讨论记录](discussion-log.md)和 [HTML 汇报](../outputs/reports/20261202-1057-generation-region.html)。
- 卡片改名及核对见 [本轮 HTML 汇报](../outputs/reports/20261202-1115-profile-name.html)。
