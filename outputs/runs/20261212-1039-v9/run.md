# v9 选路与故障记录验证

讨论编号为 `20261212-1039-v9`。以提交 `ed7449e` 中的 v8 为基线，使用本机 Mihomo v1.19.33，时间均为 2026-12-12（Asia/Shanghai）。10:39 开始实施。

## 变更前的现象

10:32:33，喵子美国 D 的 Cloud Code 检查失败。10:32:46 回读时，`Antigravity 美国自动` 已选到美国10，`fixed` 仍为 D，顶层 `Antigravity` 也仍直指 D。TUN 和本地代理的 OAuth 与 Cloud Code 新连接均超时。独立探测中美国10 和美国 M 各三轮收到预期响应，D 三轮均超时。这个现象能解释新连接为何没用上已选出的备用节点。早前 Google 返回的地区错误另行记录。

## 方案与规则

- 用 `verge-mihomo -t` 校验 [v9](../../../version/双订阅分流-v9.yaml)，对比 [v8](../../../version/双订阅分流-v8.yaml) 的策略组和订阅定义。四个 Agy 订阅检查的间隔由 180 秒改为 60 秒，自动组由 300 秒改为 60 秒。美国自动候选、手选列表、150 毫秒容差、4.5 秒超时、ChatGPT 测速和其他业务组保持原值。
- 对同一匹配类型、条件和修饰符保留先出现的目标。保留 `no-resolve` 差异，进程名按大小写等价处理。合并 306 条后置重复条件，另以 22 条明确的 Google AI 规则替换原有 4 条规则。方案从 7,834 条变为 7,546 条，净减少 288 条。客户端另加一条 Ubuntu 网络连通检查直连规则。
- Google AI 覆盖范围参考 [Google Code Assist 端点说明](https://docs.cloud.google.com/gemini/docs/codeassist/set-up-gemini)和 [NotebookLM 区域端点说明](https://docs.cloud.google.com/gemini/enterprise/notebooklm-enterprise/docs/api-notebooks)。Agy 进程访问本机和局域网仍直连，其他请求优先走 Agy。普通进程按域名和业务规则分流。OpenAI 的域名规则仍优先于 Codex 进程规则。

## 独立内核校验

用 Clash Verge 的两份当前订阅建立私有临时副本。将节点服务器解析到实际地址，绑定物理网卡，避免隔离内核解析到 TUN 的虚拟地址。副本仅用于测试。以 `python3 -B src/verify_antigravity_routing.py` 校验 v9，未传入模型生成参数。8 个阶段共 67 项断言通过。

| 项目 | 观察结果 |
| --- | --- |
| 进程和默认选择 | `agy-node` 命中 Antigravity，出口为美国10，两个地区查询均为 US。三个自动组都没有固定节点。 |
| 网页和 API | Gemini、NotebookLM 五个网页域以及 Cloud Code、AICode、Vertex AI 和 Discovery Engine 的抽查域名进入 Antigravity。 |
| 空 POST | OAuth 返回 400，Cloud Code 返回 401，均符合未提供认证信息的预期。 |
| 连接保持 | 纯 IP 的 TLS SNI 命中 Agy。单条 TLS 连接连续 6 次得到预期 404，无 EOF。 |
| 业务回归 | YouTube、ChatGPT、GitHub、国内流量、局域网、Ubuntu 和普通进程的 Safe Browsing 均命中预期分组。此处判断分流路径。 |

在仓库根目录直接运行 `python3 -B src/verify_antigravity_routing.py`，本地存档订阅下的 v9 也通过 67 项断言，此时选中喵子美国 M。显式指定 `version/双订阅分流-v8.yaml` 做隔离回归，53 项通过。存档订阅和客户端订阅更新时间不同，选路可能不同。两份订阅均未改动。

## 故障切换模拟

独立 Mihomo 沿用 v9 的顶层选择、美国自动候选和 Gemini 规则，三个候选均由本机回环代理模拟。第一条 Gemini 请求经过美国10。停掉模拟的美国10，等待健康检查判定失败后，再建一条连接。新连接经过喵子美国 D。两次都返回 HTTP 200，顶层均经过美国自动，自动组没有固定选项。模拟使用 2 秒探测周期，约 10 秒观察到切换。真实服务和本机节点未参与模拟。

检查自动组时参考 [Mihomo 选择代码](https://github.com/MetaCubeX/mihomo/blob/v1.19.33/adapter/outboundgroup/urltest.go#L96-L133)。60 秒为计划检查周期，无法保证每次请求在 60 秒内恢复。已建立的流式连接不会迁移到新节点。

## 本机事件记录

使用 `python3 src/monitor_routing.py --install-service` 在当前用户下安装并启用服务。10:44 首次记录到 Agy 经美国自动选中美国10，三组均无固定选择。事件目录仅用户可读写和进入，文件权限为 0600。使用 `systemctl --user show clash-routing-monitor.service` 核对自动启动和运行状态。

处理最近的 Agy 日志样本时，分类器分别识别出 10:22:35 的地区拒绝和 10:23:07 的 Cloud Code EOF。系统服务只跟踪启动后的新日志。分类次数反映日志条数，同一请求可能产生多行记录。原文、访问内容、账号与节点连接参数均不随报告提交。

运行 `python3 -B -m unittest discover -s src/tests -v`，4 个测试通过。覆盖固定选择、切换、节点失效与恢复、内核断线恢复、日志分类与轮转、重复汇总及隐私保护。另通过 systemd 单元校验。第二个守护进程被互斥锁阻止，重启原服务后生成了新基线，服务仍为 enabled / active。

## 线上选择与节拍

清除 Agy、飞鸟云和喵子三个自动组的固定节点，并同步 Clash Verge 的持久选择。完整合并配置通过 `verge-mihomo -t`。第一次重新激活时，运行设置比对未通过，部署保护将卡片还原。再次加载后，内核设置和选择器复核通过，TUN、系统代理、端口与连接关闭偏好均已恢复或保留原值。

将活动卡片改名为 `双订阅分流-v9`，核对活动配置与仓库 v9 字节一致。内核载入 7,547 条规则。持久记录中顶层指向美国自动，三个自动组均无指定节点记录，运行时 `fixed` 为空。美国10 连续三次检查时间为 10:45:34、10:46:34、10:47:34，间隔约 59.8 和 60.0 秒。喵子美国 M 为 10:45:35、10:46:35、10:47:35。完成时间受网络时延影响。

在 TUN 和系统代理两种入口向 OAuth 和 Cloud Code 发空 POST，两组均分别返回 400、401。Gemini、NotebookLM 经 Agy，YouTube API 仍走 YouTube。10:46:06 的 AICode 后台配置请求出现了地区拒绝，记录服务已归类。单独从临时目录调用一次 `agy --print`，以 `gemini-4-neon-low` 请求回复固定短句，TUN 中新连接经过 `Antigravity → Antigravity 美国自动 → 美国10`，生成请求被 Google 以地区条件拒绝。

10:47:25 至 10:47:38 使用同一账号、同一模型和同一固定短句，在隔离代理分别测试喵子美国 D 和美国 M。两者的 OAuth 与 Cloud Code 空请求都能收到预期响应。美国 D 生成了 `OK`，美国 M 收到地区拒绝。10:48:09 现场回读时，自动组已自行切到 D。三条线路仍在池中。一次短句成功无法证明长期稳定。

10:48:30 至 10:48:46 通过本机 TUN 复验，真实连接经过 `Antigravity → Antigravity 美国自动 → 喵子美国 D`，Neon Low 返回 `OK`。请求结束时自动组已改选美国10。记录服务也在 10:47:43 和 10:48:43 分别采样到上述两次切换。整个部署共发起 4 次最短生成测试，未将生成测试设为定期任务。
