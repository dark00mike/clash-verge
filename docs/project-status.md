# 当前项目状态

- 项目按需设计和保存 Clash Verge 策略组及分流方案。
- 最近更新为 2026-12-02 10:38（Asia/Shanghai）。对应讨论 `20261202-1038-antigravity-oauth`。
- 当前默认方案为 [双订阅分流 v4](../version/双订阅分流-v4.yaml)。Antigravity 主备优先用 `美国06`，按照 OAuth `/token` 的 `HEAD` 探测结果选节点。订阅侧保留 Cloud Code 探测。
- 本机 Clash Verge 的当前本地配置已更新为 v4 内容。订阅卡片沿用原显示名 `双订阅分流-v3`。内核确认 Antigravity 当前经 `美国06` 出站。
- 热加载后，OAuth 和 Cloud Code 的空 POST 分别返回 HTTP 400 和 401。TUN 与本地代理各通过三轮，`agy models` 返回 20 个模型。AICode 后台 `FetchConfig` 曾另报地区资格 403。
- 使用本机订阅隔离运行 v4，8 个阶段均通过，包括主备候选、持久 TLS、YouTube 分流和自动组。
- 校验入口为 `python3 src/verify_antigravity_routing.py`。本地订阅位于 `profiles/`，备份位于 `data/subscriptions/`。订阅和根目录 `geoip.metadb` 仅保存在本机。
- 远程地址与目录见 [README](../README.md)。排查证据见 [讨论记录](discussion-log.md)和 [HTML 汇报](../outputs/reports/20261202-1038-antigravity-oauth.html)。
