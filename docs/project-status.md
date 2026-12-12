# 当前项目状态

- 最近更新为 2026-12-12 11:28（Asia/Shanghai）。对应讨论 `20261212-1117-v11`。默认方案为 [双订阅分流 v11](../version/双订阅分流-v11.yaml)。本机活动卡片显示 `双订阅分流-v11`，配置与仓库文件一致。
- 向日葵、ToDesk、AnyDesk、TeamViewer、RustDesk、Remmina 和 GNOME 远程桌面使用专用直连规则。内核已载入 7,580 条规则，包含客户端增加的 Ubuntu 联网检查。新增或前移的 43 条远控规则均指向内置 `DIRECT`，不会跟随 `🎯 国内流量` 的选择。
- 本机完成原位热加载，保留了 12 条向日葵连接。访问向日葵和 ToDesk 官网的 4 次新请求与 3 个同名进程探针均命中直连。最终综合校验 118 项通过，其中 50 项检查远控分流。既有连接仍可能显示旧策略链。只有 IP 的新连接依赖进程识别，未识别时继续按后续规则分流。
- `Antigravity` 已保存为 `Antigravity 美国自动`。自动组无固定选择，精确包含飞鸟云 `美国11`、`美国08`、`美国01`、`美国06`、`美国07` 及喵子 `🇺🇸 美国 🄳`。美国01-hy2 不在组内。喵子美国 C、美国 M、飞鸟云美国10 和日本15 只供 Agy 手选。
- Cloud Code 检查周期为 60 秒，切换容差为 150 毫秒。Antigravity、Gemini 和 NotebookLM 仍共用 Agy。候选依据见[美国节点实测](../outputs/runs/20261212-1053-google-us/run.md)和 [v10 上线记录](../outputs/runs/20261212-1111-v10/run.md)。本次没有请求模型生成。
- 只读记录服务 `clash-routing-monitor.service` 运行中，操作方法见 [README](../README.md#本机故障记录)。本次的[验证记录](../outputs/runs/20261212-1117-v11/run.md)、[离线汇报](../outputs/reports/20261212-1117-v11.html)和[讨论记录](discussion-log.md)已关联。
