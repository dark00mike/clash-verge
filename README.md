# Clash Verge 策略组方案

设计、校验和保存 Clash Verge / Mihomo 的双订阅策略组及分流规则。按需维护方案，另有一个在本机登录后运行的只读记录服务。远程仓库见 [GitHub](https://github.com/dark00mike/clash-verge)。

## 目录

| 路径 | 用途 |
| --- | --- |
| `version/` | 策略组与分流方案，承担项目配置目录的职责。修改好的方案放在这里。 |
| `profiles/` | 方案通过 `proxy-providers` 读取的本地订阅配置。 |
| `data/subscriptions/` | 本地订阅原件备份，分别以 `飞鸟云.yaml` 和 `喵子.yaml` 保存。 |
| `docs/` | [当前状态](docs/project-status.md)和[讨论记录](docs/discussion-log.md)。 |
| `outputs/reports/` | 每轮任务的离线 HTML 汇报。 |
| `reference/` | 外部资料与参考笔记。空目录可在克隆后用 `mkdir -p reference` 补齐。 |
| `skills/` | 项目自带的 [project-manager 技能](skills/project-manager/SKILL.md)。 |
| `src/` | [分流校验](src/verify_antigravity_routing.py)、[本机事件记录](src/monitor_routing.py)及测试。 |
| `geoip.metadb` | 本地 GeoIP 数据，供 Mihomo 配置校验使用。 |

## 策略组方案

- [双订阅分流 v11](version/双订阅分流-v11.yaml)是当前默认方案。向日葵、ToDesk 等远控软件固定直连，Agy 的自动和手选节点沿用 v10。详见[本机验证](outputs/runs/20261212-1117-v11/run.md)。
- [双订阅分流 v10](version/双订阅分流-v10.yaml)保留对照。`Antigravity 美国自动` 只包含飞鸟云 `美国11`、`美国08`、`美国01`、`美国06`、`美国07` 和喵子 `🇺🇸 美国 🄳`。顶层保留这六个节点及原有手选项，其中喵子 `🇺🇸 美国 🄲`、`🇺🇸 美国 🄼`、飞鸟云 `美国10`、`日本15` 只供手选。名单依据见 [Google AI 逐节点实测](outputs/runs/20261212-1053-google-us/run.md)。
- [双订阅分流 v9](version/双订阅分流-v9.yaml)保留对照。Antigravity、Gemini、NotebookLM 及相关登录和模型接口共用 `Antigravity` 组。普通 Google API 按应用或通用规则分流，YouTube API 有独立规则。v10 沿用这些规则。
- [双订阅分流 v8](version/双订阅分流-v8.yaml)保留对照。移除 `Antigravity 美国稳态主备`，默认选择 `Antigravity 美国自动`。
- [双订阅分流 v7](version/双订阅分流-v7.yaml)保留对照。Antigravity 美国稳态主备顺序为 `美国10`、喵子 `🇺🇸 美国 🄳`、`🇺🇸 美国 🄼`。美国自动使用同一批候选。
- [双订阅分流 v6](version/双订阅分流-v6.yaml)保留对照，主备为 `美国10`、`日本15`。
- [双订阅分流 v5](version/双订阅分流-v5.yaml)保留对照，Antigravity 仅使用喵子 `🇺🇸 美国 🄼`。
- [双订阅分流 v4](version/双订阅分流-v4.yaml)保留对照。它引入 OAuth `/token` 健康检查，主备候选中有出口在实际生成时返回地区错误。
- [双订阅分流 v3](version/双订阅分流-v3.yaml)保留对照。Antigravity 使用粘性主备和 Cloud Code 健康检查。
- [双订阅分流 v2](version/双订阅分流-v2.yaml)保留对照（双订阅美国 `url-test` + `sniffer` 方案）。
- [双订阅分流 v1](version/双订阅分流.yaml)保留对照，部分进程路径规则使用本机路径。
- 日常方案修改通过 Git 提交保存，正式冻结使用 Git 标签。

### 远程桌面直连

在规则模式下，向日葵、ToDesk、AnyDesk、TeamViewer 和 RustDesk 的指定进程或域名优先命中 `DIRECT`。本机的 Remmina 和 GNOME 远程桌面按进程匹配。切换 `🎯 国内流量` 不影响这些规则。已有连接可能继续显示建立时的策略链，查看新连接可确认当前分流。

只连 IP 时需要内核识别到进程。规则不按通用端口匹配，也没有把全部贝锐域名或共享服务改为直连。

运行 `python3 src/verify_antigravity_routing.py --remote-desktop-only` 可单独验证 v11 的远控规则。测试使用本机回环地址、独立的 Mihomo 进程和本地 GeoIP 数据，无需连接远端设备或读取订阅。

### 保持自动选择

导入或重载后，检查 `Antigravity` 顶层选中了 `Antigravity 美国自动`。在美国自动、飞鸟云的 `自动选择` 和喵子的 `♻️ 自动选择` 内保留自动模式。手动点击具体节点可能再次固定该组。客户端会记住选择，导入 YAML 时原来保存的选择可能继续生效。

美国自动每 60 秒检查一次 Cloud Code，保留 150 毫秒切换容差。节点按名称精确匹配，`美国01-hy2` 不会被当成 `美国01`。健康检查用于判断 Cloud Code 的可达性，服务端地区资格和实际模型生成需要另行验证。切换影响新连接，已经中断的请求需要重试。

## 本机校验

从项目根目录运行。脚本需要 Python 3、PyYAML、`/usr/bin/verge-mihomo`，完整校验还会使用本机 Antigravity 和网络连接。

```bash
python3 src/verify_antigravity_routing.py
python3 src/verify_antigravity_routing.py version/双订阅分流-v11.yaml
```

如需验证 Google 模型实际生成，先登录 `agy`，然后运行以下命令。检查会用当前账号向模型发送一次固定测试短句。

```bash
python3 src/verify_antigravity_routing.py --generation-model gemini-4-neon-low
```

各版本方案通过 Mihomo 数据目录下的 `profiles/` 读取订阅。克隆后，从 Clash Verge 导出对应订阅，按方案中的 provider 路径放回。若本机有备份，`data/subscriptions/飞鸟云.yaml` 对应 `profiles/RTDoapXPR1dR.yaml`，`data/subscriptions/喵子.yaml` 对应 `profiles/RQFkMMru5OhB.yaml`。可从本机 Mihomo 数据目录补齐该版本使用的 GeoIP 文件。订阅原件和 GeoIP 数据只保存在本机，未线上备份。

## 本机故障记录

Linux 用户服务 `clash-routing-monitor.service` 约每 10 秒只读查询一次本机 Mihomo，并从启动时的文件末尾跟踪 Agy 日志。它记录节点切换、固定选择、健康变化和错误类别。采样时看到的节点可以辅助排查，无法证明某一历史请求一定经过该节点。短于采样间隔的切换可能遗漏。服务独立于 YAML，事件文件留在本机，每个约 1 MiB，保留当前文件和 3 个轮转副本。

查看服务状态和最近 20 条事件。

```bash
systemctl --user status clash-routing-monitor.service --no-pager
tail -n 20 "${XDG_STATE_HOME:-$HOME/.local/state}/clash-routing-monitor/events.jsonl"
```

在项目根目录运行 `python3 src/monitor_routing.py --once` 可查看当前选路和健康状态。关注 `Antigravity` 的 `chain` 是否经过美国自动，以及 `fixed` 是否为空。该命令不切换节点。

在新机器安装并启动服务，或在项目移动后重新登记脚本路径。

```bash
python3 src/monitor_routing.py --install-service
```

停用自动记录时运行 `systemctl --user disable --now clash-routing-monitor.service`。此操作保留已有记录，不改变代理配置。

## 项目维护

AI 协作入口见 [AGENTS.md](AGENTS.md)。如需手动清理 `.tmp/disposable/`，在项目根目录运行以下命令。 [维护规则](skills/project-manager/references/maintenance.md)

```bash
python3 -X utf8 skills/project-manager/scripts/clean_temp.py --root "$PWD"
```
