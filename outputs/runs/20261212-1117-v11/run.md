# v11 远程桌面直连验证

讨论编号为 `20261212-1117-v11`。基线是 `6125494` 的 [v10](../../../version/双订阅分流-v10.yaml)。本次在 2026-12-12 11:17（Asia/Shanghai）开始，使用本机已安装的应用、Clash Verge 当前订阅和 [v11](../../../version/双订阅分流-v11.yaml)。

## 原有行为

- v10 把 5 个进程名和 5 个域名后缀交给 `🎯 国内流量`。检查时该组选择了 `DIRECT`，12 条向日葵连接都经过这个组，包括两条没有域名的 UDP 连接。切换该组会改变新连接的去向。
- 安装目录中有 `ToDesk`、`ToDesk_Service` 和 `ToDesk_Session`，旧规则只列出了前两个。向日葵目录中有 `sunloginclient`、`sunloginclient_desktop` 和 `oray_rundaemon`。本机还安装了 Remmina 和 GNOME 远程桌面。

## 匹配范围

- v11 将 24 条精确进程规则和 19 条域名规则置于方案顶部，目标均为 `DIRECT`。移去上述 10 条旧规则，保留其余 7,536 条规则的原顺序。与 v10 比较，策略组、订阅引用、DNS、嗅探、连接保活等设置不变。
- [向日葵登录说明](https://service.oray.com/question/831.html)列出了分版本的登录服务器。本机也出现了带 Linux 标记的登录地址和带编号的 P2P 域名。两类使用带首尾边界的正则，其余只采用特定子域或服务名。没有将整个 `oray.com`、`oray.net`、第三方统计域名或通用端口改为直连。
- 根据[ToDesk 通信域名](https://www.todesk.com/helpcenter/solo-63.html)、[AnyDesk 服务器说明](https://support.anydesk.com/v1/docs/firewall)和 [TeamViewer 网络说明](https://www.teamviewer.com/cn/global/support/knowledge-base/teamviewer-remote/troubleshooting/ports-used-by-teamviewer/)，核对了各自专用域名。RustDesk 规则覆盖客户端及[自托管服务进程](https://rustdesk.com/docs/en/self-host/rustdesk-server-pro/faq/)。Remmina 和 GNOME 远程桌面只按进程匹配。

## 本机启用

- 用 `verge-mihomo -t` 校验方案和客户端合并配置。11:22:18 通过本机 Unix 套接字向运行中的内核提交合并配置，使用 `PUT /configs?force=false`。同步更新当前本地卡片的方案文件和合并文件。
- 内核进程保持不变，热加载前的 12 条向日葵连接在加载后仍全部存在。没有关闭远控会话。旧连接保留建立时的策略链。运行中的规则数从 7,547 变为 7,580，包含客户端在 7,579 条方案规则前增加的 Ubuntu 联网检查。远控规则位于其后、业务规则之前。
- 通过原生界面将活动卡片改名为 `双订阅分流-v11`，再次读取当前本地方案、合并文件和内核规则，三者一致。保留系统代理、TUN、手选状态和 Agy 六候选，三个自动组均无固定选择。没有重启应用或内核，未做重启恢复测试。

## 在线核验

| 请求 | 结果 | 路由依据 |
| --- | --- | --- |
| 通过 TUN 访问向日葵、ToDesk 官网 | 2 次 HTTP 200 | 两个域名后缀分别命中，捕获到的连接均只经过 `DIRECT` |
| 通过本地混合代理端口访问相同站点 | 2 次 HTTP 200 | 同一组直连规则的命中计数分别增加 |
| 临时将 curl 副本命名为 `sunloginclient`、`ToDesk_Service` 和 `ToDesk_Session`，分别访问对应官网 | 3 次 HTTP 200 | 对应的 3 条进程规则各有命中，两个 ToDesk 探针还捕获到仅含 `DIRECT` 的连接链 |

以上 7 次请求在 11:23:34 结束。11:26:29，运行内核记录到 `ToDesk_Service` 规则另一次命中。没有人为发起远控会话，单凭规则计数无法判断是否建立了桌面连接或传输质量如何。

## 隔离核验

运行 `python3 -B src/verify_antigravity_routing.py --remote-desktop-only`。独立内核载入方案规则并将每个可选策略组固定为 `REJECT`，测试域名解析到回环地址。共 50 项通过，包括 21 个域名样例、24 个同名进程直连 IP 的样例和 5 个不应获得专用直连的对照样例。无需连接订阅节点。Windows 文件名在 Linux 下用同名进程模拟。

以 `version/双订阅分流-v10.yaml` 作为对照运行同一命令，45 个应固定直连的样例全部未通过，5 个反例均按预期被拒绝。这样可以区分固定直连和选择了直连的策略组。

### 纯 IP 的 UDP 流量

单独以本机回环 UDP 回显服务、SOCKS5 UDP 和相同的隔离规则测试。首轮未预连接 UDP 套接字，`sunloginclient` 有一次未被归属到进程规则。随后先建立套接字并等待 150 毫秒再发包，交换进程顺序复测两轮。两轮中 `sunloginclient` 和 `ToDesk_Session` 均命中各自的 `ProcessName → DIRECT` 并收到回显，普通进程均按后续规则被拒绝。

连接若既无可匹配域名又无进程信息，会落到后续规则。没有为此放宽所有 UDP 端口或目的地址的匹配范围。

## 综合校验及复测

用当前两份订阅的本地副本在隔离目录运行 `python3 -B src/verify_antigravity_routing.py version/双订阅分流-v11.yaml`，未启用模型生成。校验器保留旧版检查，已核对 v2 至 v11 的文件名识别及 v4 至 v11 的自定义名称识别。

- 首次运行时，68 项既有检查全部通过，远控部分的 `SunloginService.exe` 同名探针有一次失败。第二轮远控 50 项全部通过，访问 YouTube 首页的外部请求未建立连接，curl 返回 HTTP 000，未获取到该连接的路由记录。
- 高密度连续启动同名进程时，5 轮共发生 5 次本地 HTTP 请求未成功，均在重试一次后通过。校验器改为独立读取内核日志，明确记录重试，并将相邻进程探测间隔调整为 75 毫秒。调整后，单独的远控检查连续 5 轮全部通过，250 个样例均未触发重试。等待时间只用于测试，不改变本机应用的连接行为。
- 11:28:18 使用最终校验器和本机订阅副本完成最后一轮综合校验，8 个既有阶段的 68 项检查和远控的 50 项检查全部通过，共 118 项，无需重试。此前未建立的 YouTube 首页请求本次命中正确策略组，未修改 YouTube 分流。
