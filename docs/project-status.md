# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-02 10:48（Asia/Shanghai）。对应讨论 `20261202-1048-rollback-v3`。
- 用户反馈 v4 下 Google AI 无法回答，已把本机活动订阅、运行内核和校验脚本默认方案恢复为 [双订阅分流 v3](../version/双订阅分流-v3.yaml)。[v4](../version/双订阅分流-v4.yaml)保留对照。
- Mihomo 配置校验通过。内核确认 Antigravity 已恢复 v3 的 Cloud Code 健康检查和候选顺序，复测时由主备组选择 `美国01`。
- 回退后 OAuth 和 Cloud Code 在 TUN、本地代理两条路径都收到预期 HTTP 响应。实际对话生成待验证。
- 校验入口为 `python3 src/verify_antigravity_routing.py`。订阅和 GeoIP 数据仅保存在本机。
- 远程地址与目录见 [README](../README.md)。回退证据见 [讨论记录](discussion-log.md)和 [HTML 汇报](../outputs/reports/20261202-1048-rollback-v3.html)。
