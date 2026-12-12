# 讨论记录

按时间追加。结论变更时注明被取代的条目。

## 20261124-0920-layout · 按 projman 整理策略组项目

- 时间为 2026-11-24 09:20（Asia/Shanghai）。
- 用户要求按 projman 完善目录，并明确修改好的版本方案放入 `version/`。该目录承担项目配置目录的职责。
- `version/双订阅分流.yaml` 和 `version/双订阅分流-v2.yaml` 保留原有方案内容。验证脚本默认读取 v2，显式配置路径继续按原有规则解析。
- 原先 `version/` 下的 `飞鸟云.yaml` 和 `喵子.yaml` 移到 `data/subscriptions/`。两者与 `profiles/` 中对应的运行文件逐字节一致。Git 忽略这两个目录中的订阅原件及 GeoIP 本地数据。
- 补齐 README、AGENTS、当前状态、讨论记录、汇报及参考目录，保留项目技能。以用户提供的 GitHub 仓库作为 `origin`，默认分支为 `main`，提交身份沿用本机其他项目使用的 GitHub 隐私邮箱。
- 两份方案通过 `verge-mihomo -t`；方案引用的本地订阅文件存在，验证脚本通过语法和路径检查。全链路联网验证留待需要时执行。
- [本轮 HTML 汇报](../outputs/reports/20261124-0920-layout.html)

## 20261124-0930-move-verify-to-src · 将验证脚本迁入 `src/`

- 时间为 2026-11-24 09:30（Asia/Shanghai）。
- 用户决定将根目录下的 `verify_antigravity_routing.py` 移入 `src/`。本决定取代 `20261124-0920-layout` 中验证脚本位于根目录的布局约定，其余目录约定保持不变。
- 实际改动：创建 `src/` 并迁移 `verify_antigravity_routing.py` -> `src/verify_antigravity_routing.py`；将脚本中 `WORKSPACE` 调整为向上取项目根目录并同步顶部 `Usage` 示例；更新 `README.md` 目录表与本机校验命令。
- 验证：脚本通过 Python AST 语法检查与模块导入路径检查（`WORKSPACE` 正确指向项目根目录，`profiles/` 与默认方案 `version/双订阅分流-v2.yaml` 可访问）；以 `WORKSPACE` 为数据目录运行 `verge-mihomo -t`，`version/双订阅分流-v2.yaml` 与 `version/双订阅分流.yaml` 均通过。本次为目录迁移，未重跑全链路联网探测。
- 下一步：后续可复用脚本继续收拢在 `src/`，策略组方案继续保存在 `version/`。
- [本轮 HTML 汇报](../outputs/reports/20261124-0930-move-verify-to-src.html)

## 20261124-0952-v3-antigravity-stable · 基于 SSE 断流与地区拦截分析迭代 `双订阅分流-v3`

- 时间为 2026-11-24 09:52（Asia/Shanghai）。
- 用户补充了来自 `database` 排查的根因结论（400 地区拦截 + SSE 长连接 `unexpected EOF` 双会话同秒断流），决定基于该结论设计并上传 v3 方案。本决定取代 `20261124-0920-layout` / `20261124-0930-move-verify-to-src` 中“默认方案为 v2”的约定，默认方案升级为 `version/双订阅分流-v3.yaml`（v2 与 v1 保留对照）。
- 实测依据（09:46 全部 15 个美国节点直测）：喵子 `🇺🇸 美国 🄳`（DMIT 洛杉矶直连）139–146ms 全天稳定；`🇺🇸 美国 🄼` 虽然 `gstatic` 644ms 可通但 `daily-cloudcode-pa` 超时；`🇺🇸 美国 🄲`（Cloudflare 中转）超时且易在长连接静默期断流；飞鸟云白天有 9 个美国节点恢复可用（如 `美国02`/`03`/`05`/`09`，149–170ms，实测均落地洛杉矶 Akamai/Linode），凌晨曾全超时。
- 实际改动：
  - 新增 `version/双订阅分流-v3.yaml`：显式开启 TCP 保活 `keep-alive-idle: 15` / `keep-alive-interval: 15`；将喵子美国节点按无重叠分区拆分为 `antigravity-miaoz-direct` / `antigravity-miaoz-transit` / `antigravity-miaoz-cf`，配合 `antigravity-feiniaoyun` 全部改为直测 `https://daily-cloudcode-pa.googleapis.com`（`expected-status: 200/401/403/404`）；`Antigravity` 默认策略改为粘性 `Antigravity 美国稳态主备`（`fallback`：`🇺🇸 美国 🄳` → 飞鸟云美国 → `🇺🇸 美国 🄼`，把 `🇺🇸 美国 🄲` 移出自动与主备池）；规则层在保护 `DOMAIN,youtubei.googleapis.com,📺 YouTube` 前提下新增 `DOMAIN-SUFFIX,googleapis.com,Antigravity` 全量兜底。
  - 升级 `src/verify_antigravity_routing.py`：默认指向 `version/双订阅分流-v3.yaml`，新增 TCP keep-alive 核验、CF 隔离校验、单条持久 TLS keep-alive 连续 6 次请求防 EOF 检测及 `youtubei.googleapis.com` 防误伤校验。
  - 同步更新 `README.md`、`docs/project-status.md` 与本轮 HTML 汇报。
- 验证：`verge-mihomo -t` 独立校验与本机 Clash Verge 全合并模拟（含 TUN、`Merge.yaml`、`Script.js`）均 3ms 通过；`python3 -B src/verify_antigravity_routing.py version/双订阅分流-v3.yaml` 8 个阶段全部 46 项 100% 通过（主备默认锁定 `🇺🇸 美国 🄳` 出口 `179.255.150.157` US/Los Angeles DMIT，持久 TLS 连接 6/6 无 EOF，自动组切换到 `美国12` 出口 `172.233.149.182` US，`youtubei.googleapis.com` 保持走 `📺 YouTube`）。
- 附本机客户端配套建议（YAML 之外）：关闭两份远程订阅的后台 `allow_auto_update` 避免任务中途触发核心重载，长任务期间避免手动切节点（或关闭 `auto_close_connection`），并可按需测试纯 TUN 或将 TUN 栈由 `gvisor` 切为 `mixed`。
- [本轮 HTML 汇报](../outputs/reports/20261124-0952-v3-antigravity-stable.html)

## 20261202-1038-antigravity-oauth · 修复 Antigravity OAuth EOF

- 时间为 2026-12-02 10:38（Asia/Shanghai）。用户报告 `loadCodeAssist` 因 `oauth2.googleapis.com/token` 返回 EOF 而失败。
- 10:29 的应用日志确认失败发生在 OAuth 换取令牌时。同期 Antigravity 的 Cloud Code 连接经过 v3 首选 `🇺🇸 美国 🄳`。隔离探测中，该节点的 OAuth 与 Cloud Code POST 都超时。10:31 的 AICode 后台请求经过备用 `美国01`，Google 返回地区资格 403。
- v3 的主备组以 Cloud Code 根路径的 HEAD 响应判断可用，节点记录中没有 OAuth 探测。v4 把主备组的检查改为 OAuth `/token`，使用实测的 HTTP 404 作为 HEAD 探测的成功条件。订阅继续探测 Cloud Code。自动组保留 Cloud Code 测速，主备与自动组使用同一批候选。
- 首选顺序为 `美国06`、`美国02`、`美国04`、`美国07`、`美国08`、`🇺🇸 美国 🄼`、`🇺🇸 美国 🄳`。`美国06` 的两个 POST 均返回了 Google 响应，且在已测美国出口中 Cloud Code 延迟较低。`🇺🇸 美国 🄳` 保留在末位，等待自身健康检查恢复。Antigravity 的手动节点选项仍可用。
- 将 v4 热加载到本机正在运行的内核，并写入当前本地订阅文件。原订阅卡片名继续显示 `双订阅分流-v3`。配置保持原有规则、TUN 和 TCP 保活。验证脚本默认指向 v4，并发送两个真实路径的无凭据空 POST，检查 HTTP 400 和 401。
- 热加载后，两条代理入口各通过三个 OAuth POST 和三个 Cloud Code POST。TUN 与本地代理的连接记录均确认实际链路为 `Antigravity` → `Antigravity 美国稳态主备` → `美国06`。运行内核对 `美国06` 的 OAuth 和 Cloud Code 探测均通过，对 `🇺🇸 美国 🄳` 的两项检查均失败。`agy models` 返回 20 个模型。
- 使用当前客户端订阅的隔离副本重跑验证脚本，8 个阶段全部通过。主备选 `美国06`，同一 TLS 连接连续六次探测成功，`youtubei.googleapis.com` 仍命中 `📺 YouTube`。仓库本地订阅快照的隔离运行中还观察到主备选 `美国07`，两个 POST 均通过。
- 切到 `美国06` 后，应用日志在 10:35 记录了新的 `loadCodeAssist` 和 `fetchAvailableModels` 请求。AICode 后台 `FetchConfig` 在切换后仍出现过地区资格 403。当前测试覆盖令牌端点的传输与模型列表。 [Google Antigravity 资格说明](https://antigravity.google/docs/faq)
- [本轮 HTML 汇报](../outputs/reports/20261202-1038-antigravity-oauth.html)

## 20261202-1048-rollback-v3 · 恢复 v3

- 时间为 2026-12-02 10:48（Asia/Shanghai）。用户反馈 v4 下 Google AI 无法回答，要求退回上一版。
- 本次决定取代 `20261202-1038-antigravity-oauth` 中启用 v4 的决定。保留 v4 文件和其提交，当前默认方案恢复 v3。
- 将仓库中的 v3 内容写回 Clash Verge 当前本地订阅，同时把合并配置热加载到运行内核。校验脚本默认打开 v3，显式指定 v4 时仍执行 v4 检查。
- 合并配置通过 `verge-mihomo -t`。内核显示 v3 的 Cloud Code 健康检查和主备候选，复测时 `美国01` 出站。四条空 POST 探测均通过，OAuth 返回 400，Cloud Code 返回 401。验证范围为加载、策略生效和端点连通，实际对话生成待验证。
- [本轮 HTML 汇报](../outputs/reports/20261202-1048-rollback-v3.html)

## 20261202-1057-generation-region · 修复实际生成的地区拒绝

- 时间为 2026-12-02 10:57（Asia/Shanghai）。用户提供 Trajectory 和 TraceID，Google 返回 HTTP 400 `FAILED_PRECONDITION`，错误为 `User location is not supported for the API use.`。应用日志在 v4 和回退后的 v3 都有记录。
- 之前的 OAuth、空 POST、模型列表和 TLS 校验只证明传输及初始化可达。应用生成请求使用 `daily-cloudcode-pa.googleapis.com/v1internal:streamGenerateContent`，Google 在这一步还会判定地区资格。
- 保持账号和测试短句一致，经隔离 Mihomo 逐个指定出口。`美国06` 在 Hydrogen Low 返回 `OK`，在 Neon Low 返回同款地区 400。`美国02` 两个模型都返回地区 400。`美国01` 和 `美国04` 初测通过，在重复 Hydrogen Low 请求中间歇返回地区 400。`美国07` 在两个模型都失败，`美国08` 在 Hydrogen Low 失败。`🇺🇸 美国 🄼` 多轮均返回 `OK`。隔离内核记录证实请求走所指定的出口。
- v5 取代 `20261202-1048-rollback-v3` 的当前默认决定。Antigravity 主备、自动、手动直选和喵子专线只保留 `🇺🇸 美国 🄼`。移除 Antigravity 的飞鸟云专线选项及其组。保留 OAuth 和 Cloud Code 健康检查，其他分流规则沿用 v4。当前本机活动订阅已写回 v5，卡片沿用原显示名。
- 校验脚本增加 `--generation-model`。选用该参数时，`agy` 使用本机登录态，经隔离代理发一次固定测试短句。脚本判断真实返回和分流路径，并区分地区错误。
- 线上切至 `🇺🇸 美国 🄼` 后，TUN 和本地代理的 Neon Low、Hydrogen Low 都生成成功。Clash Verge 内核确认最终 v5 只有该候选。桌面端的 Cloud Code 和 AICode 新连接也走同一出口。
- 最终版使用本机订阅在独立 Mihomo 运行校验脚本，8 个阶段全部通过。Hydrogen Low 返回 `OK`，持久 TLS 6 次无 EOF，YouTube 等规则按预期分流。Ubuntu 连通检查确认走 `DIRECT`，HTTP 响应不在该条路由断言的范围内。
- [本轮 HTML 汇报](../outputs/reports/20261202-1057-generation-region.html)


## 20261202-1115-profile-name · 同步活动订阅卡片名称

- 时间为 2026-12-02 11:15（Asia/Shanghai）。用户要求让卡片显示名与生效版本一致。
- 通过 Clash Verge 的订阅编辑界面将活动卡片改名为 `双订阅分流-v5`。界面显示与本地订阅登记均已核对，活动配置文件仍与仓库 v5 字节一致。
- 内核仍显示 Antigravity 只用 `🇺🇸 美国 🄼`。筛选依据为此前同账号、两个 Gemini 模型的重复生成结果，有效范围为本轮验证。
- [本轮 HTML 汇报](../outputs/reports/20261202-1115-profile-name.html)

## 20261203-1729-feiniaoyun-sweep · 筛选并启用飞鸟云备援

- 用户要求逐个测试飞鸟云节点，并将稳定的节点加入 Agy。v5 唯一候选喵子 `🇺🇸 美国 🄼` 在本轮前已出现 OAuth 和 Cloud Code EOF。
- 现有订阅 47 条记录，其中实际节点 41 个、提示 6 条。先测通用 HTTPS、OAuth、Cloud Code，10 个节点三项全部通过。对这 10 个节点做真实生成和持续 TLS 验证，并按当前 Agy 美国出口要求对实际美国候选再测一轮。
- `美国10`、`日本15` 均通过两轮 Neon Low、Hydrogen Low、三个端点及持续 TLS 检查。两轮 Cloudflare 和 IPinfo 均测得美国出口。`美国09` 第二轮 Neon Low 返回 EOF，未入组。
- v6 将 Antigravity 主备顺序设为 `美国10` → `日本15`，自动组、手动选择和飞鸟云专线共用两个候选。保留 `日本15` 的订阅原名。合并配置通过 Mihomo 校验，已在本机热加载，活动卡片显示 `双订阅分流-v6`。
- 本机 TUN 的 Neon Low 和本地代理的 Hydrogen Low 经 `美国10` 真实生成，隔离 Mihomo 模拟主用不可达时切到 `日本15` 并通过请求。
- 校验脚本增加了 v6 的精确候选核验。隔离环境的原始 DoH 探测失败时，使用 agy-node 按 Agy 路由获取 A 记录，随后继续裸 IP 的 TLS SNI 校验。最终复跑 8 个阶段全部通过。YouTube 和 GitHub 的检查验证了分流命中，测试时部分请求未收到 HTTP 响应。
- [逐节点实测](../outputs/runs/20261203-1729-feiniaoyun-sweep/run.md) · [本轮 HTML 汇报](../outputs/reports/20261203-1729-feiniaoyun-sweep.html)

## 20261203-1825-miaoz-restore · 恢复喵子美国节点

- 用户确认喵子此前月流量用完，充值后要求把原美国节点加回 Agy，删除 `飞鸟云美国专线`，并从美国稳态主备和美国自动移除日本节点。
- 隔离两轮核对喵子 `🇺🇸 美国 🄳`、`🇺🇸 美国 🄼`、`🇺🇸 美国 🄲` 及当前主节点 `美国10`。四个均完成双模型生成和连续 TLS。现场独立 Cloud Code 健康检查中 `🇺🇸 美国 🄲` 在 4.5 秒内未通过。
- v7 保留 `美国10` 为主，喵子 `🇺🇸 美国 🄳` 与 `🇺🇸 美国 🄼` 依次备援。美国自动使用相同候选。`🇺🇸 美国 🄲` 和 `日本15` 只作为 Antigravity 手动选择项。删除 `飞鸟云美国专线` 及其入口。
- 合并配置通过 Mihomo 校验，已热加载。活动卡片改名为 `双订阅分流-v7`，运行内核报告新候选和顺序。
- 最终隔离校验 8 个阶段均通过，包含 OAuth、Cloud Code、SNI、持续 TLS 和原有业务分流。线路激活后，线上 TUN 经 `美国10` 实际生成成功。
- [逐节点复测](../outputs/runs/20261203-1825-miaoz-restore/run.md) · [本轮 HTML 汇报](../outputs/reports/20261203-1825-miaoz-restore.html)

## 20261209-1040-remove-agy-stable-group · 删除本地 `Antigravity 美国稳态主备` 策略组

- 时间为 2026-12-09 10:40（Asia/Shanghai）。用户要求删除本地的 Agy 稳态主备策略组。
- 本决定取代 `20261203-1825-miaoz-restore` 中关于当前默认方案为 v7 且包含 `Antigravity 美国稳态主备` 的约定，v7 及更早版本继续保留在 `version/` 对照。
- 实际改动：
  - 基于 v7 新增 `version/双订阅分流-v8.yaml`：删除 `Antigravity 美国稳态主备` 策略组及其在 `Antigravity` 中的入口，将 `Antigravity` 的 `default-selected` 调整为 `Antigravity 美国自动`，并将原 YAML 锚点 `filter: '^美国10$\`^🇺🇸 美国 🄳$\`^🇺🇸 美国 🄼$'` 内联至 `Antigravity 美国自动`；其余节点候选、规则、保活与嗅探配置不变。
  - 更新 `src/verify_antigravity_routing.py` 默认指向 `version/双订阅分流-v8.yaml` 并支持 `layout = 8` 校验（核对 `Antigravity 美国稳态主备` 已移除、`Antigravity` 默认 `Antigravity 美国自动` 及手动直选）。
  - 将 v8 写入本机 Clash Verge 活动配置文件 `profiles/LDualSplitV3.yaml`，在 `profiles.yaml` 中将活动卡片改名为 `双订阅分流-v8` 并移除失效的 `Antigravity 美国稳态主备` 选中记录（保留本机当前 `Antigravity -> 🇺🇸 美国 🄳` 选择），重启 Clash Verge 完成重载。
- 验证：
  - `verge-mihomo -t` 对仓库目录、本机 Clash Verge 数据目录及完整合并模拟均 3ms 通过；
  - `python3 -B src/verify_antigravity_routing.py version/双订阅分流-v8.yaml` 全部 8 个阶段 100% 通过（隔离环境下默认走 `Antigravity 美国自动` → `🇺🇸 美国 🄼` 出口 `23.19.231.155` US，OAuth 空 POST 400、Cloud Code 空 POST 401、纯 IP SNI 嗅探、持久 TLS 6/6 无 EOF、`youtubei.googleapis.com` 保持走 `📺 YouTube`）；
  - 本机 Clash Verge 重载校验通过（`session generation 52`），运行内核 `/proxies` 确认已无 `Antigravity 美国稳态主备`，`Antigravity` 选项为 `['Antigravity 美国自动', '美国10', '日本15', '🇺🇸 美国 🄼', '🇺🇸 美国 🄳', '🇺🇸 美国 🄲']`，本机 TUN `agy-node` 实测出口 `179.255.150.157`（US / LAX）。
- [本轮 HTML 汇报](../outputs/reports/20261209-1040-remove-agy-stable-group.html)

## 20261212-1039-v9 · 恢复自动选路并记录本机异常

- 2026-12-12 10:39 开始（Asia/Shanghai）。本机检查发现 Agy 顶层直指美国 D，内层也固定优先 D。故障时内层已切换，实际新请求仍走 D。用户要求落实优化清单第 1、2、6、7、8、9 项。本次取代上轮 v8 默认版本和保留手选 D 的决定。
- 新增 [双订阅分流 v9](../version/双订阅分流-v9.yaml)。将顶层持久选择设为美国自动，清除 Agy、飞鸟云、喵子自动组的固定节点。四个 Agy 节点来源和美国自动组改为 60 秒检查一次。继续使用原有美国10、D、M 三候选，不恢复稳态主备或日本自动节点。未调整大流量业务归属和 ChatGPT 测速。
- Gemini、NotebookLM、Code Assist、相关 Google AI 接口和登录走 Agy。普通 Google API 由各应用或通用分流处理，保留 YouTube 例外和 OpenAI 域名优先级。合并 306 条重复条件，替换 4 条旧规则，新增 22 条具体规则，方案净减少 288 条。
- 用 Clash Verge 原生流程重新激活配置，第一次运行设置核对遇到差异，自动回退。重新加载并核对通过，卡片更名为 `双订阅分流-v9`。确认内核、合并配置、活动文件和持久选择一致，实际探测约每 60 秒一次。隔离环境验证新连接在节点故障后切换，两套 v9 订阅校验各 67 项通过，v8 回归 53 项通过。
- 启用本机只读用户服务，约每 10 秒采样策略链和节点健康状态，跟踪 Agy 新增错误并归类。4 项自动化测试和服务重启验证通过。日志留在本机。真实观测到美国10 切到 D，随后切回美国10。
- 仍需区分传输健康与地区资格。Neon Low 的 4 次短句验证中，D 隔离和本机 TUN 均返回 `OK`，美国10 和 M 各收到一次地区拒绝。保留此次指定的自动选路和节点池，后续如筛选候选应按实际模型生成复测。
- [验证记录](../outputs/runs/20261212-1039-v9/run.md) · [本轮 HTML 汇报](../outputs/reports/20261212-1039-v9.html)

## 20261212-1053-google-us · 实测 Google AI 可用的美国节点

- 2026-12-12 10:55:11–10:58:24（Asia/Shanghai）。用户希望得到当前能通过 Google 的美国节点名单。按前文 Agy 场景验证 Neon Low 真实回答，保留 v9 的配置和自动选择。
- 本机两份订阅中共 21 个美国标签，16 个确认美国出口并实测生成。10 个首轮通过，7 个复测也通过。26 次调用均有对应的 Cloud Code 连接记录。
- 飞鸟云的美国01、美国06、美国07、美国08、美国11，以及喵子的美国 D 和美国 C，两轮均使用确认的美国出口，且 Neon Low 两次回复 OK。 飞鸟云美国01-hy2、美国04、美国12 在首轮回答成功，复测时遭遇地区拒绝。美国01 与美国01-hy2 是不同节点。VLESS-美国02、04、05、06 的出口曾由两个来源同时识别为新加坡，VLESS-美国03 两轮 TLS 均失败。以上 5 条 VLESS 未调用模型。
- 当前 v9 的美国自动组中，只有喵子美国 D 两轮通过。飞鸟云美国10 和喵子美国 M 首轮均被 Google 拒绝。喵子美国 C 仅供手选，补测成功但较慢。其余 5 条通过的飞鸟云线路尚未列入 Agy 选项。 此次结果只代表测试时段，未调整节点池。
- [逐节点记录](../outputs/runs/20261212-1053-google-us/run.md) · [本轮 HTML 汇报](../outputs/reports/20261212-1053-google-us.html)

## 20261212-1111-v10 · 在本机启用 v10 的六节点美国自动组

- 2026-12-12 11:11（Asia/Shanghai）。用户采纳 [上轮实测](../outputs/runs/20261212-1053-google-us/run.md) 后建议的六个自动候选，要求保留喵子美国 C 手选、保存 v10 并在本机生效。本决定取代 v9 的默认版本和原三节点自动池。
- 在 [v10](../version/双订阅分流-v10.yaml) 中按完整名称依次列出飞鸟云美国11、美国08、美国01、美国06、美国07 和喵子美国 D。美国01-hy2 不会误入。原手动入口均保留，新五条飞鸟云线路也可手选。美国10、喵子美国 M 不再参与自动选择，喵子美国 C 和日本15 仍只供手选。
- 活动卡片更名为 `双订阅分流-v10`。重新激活后，内核、持久选择和版本文件均已核对。沿用 60 秒检查周期、150 毫秒容差、原分流规则和其余业务策略。六候选两轮检查全部通过。本机 TUN 实际经美国11 生成 `OK`。
- 校验器默认读取 v10，核对六节点顺序、手选范围和固定状态。使用当前订阅的隔离校验通过全部 69 项，包含实际手选喵子美国 C 后确认自动候选不变。客户端的手动选择没有因此改变。
- [本轮验证](../outputs/runs/20261212-1111-v10/run.md) · [离线汇报](../outputs/reports/20261212-1111-v10.html)

## 20261212-1117-v11 · 向日葵和 ToDesk 等远程桌面软件固定直连

- 2026-12-12 11:17（Asia/Shanghai）。用户要求向日葵、ToDesk 等走直连。现场检查时，v10 的远控策略受 `🎯 国内流量` 选择影响，且缺少本机的 `ToDesk_Session`。当时该组选择了直连，未发现原有向日葵连接正在走代理。
- [v11](../version/双订阅分流-v11.yaml) 取代 v10 成为当前方案。把原来的 10 条分组规则替换为 43 条优先匹配的内置 `DIRECT` 规则。结合本机安装情况将范围扩展到 Remmina 和 GNOME 远程桌面，并覆盖 AnyDesk、TeamViewer、RustDesk。保留其他业务规则、原有策略组和 Agy 六个自动候选。
- 活动卡片更名为 `双订阅分流-v11`。热加载保留 12 条向日葵连接。向日葵和 ToDesk 两个站点在 TUN 与代理端口均直连，另用临时同名进程验证进程分流，未新建实际远控会话。
- 校验器默认读取 v11。新增 `--remote-desktop-only`，在独立内核中让所有策略组拒绝连接，50 项检查通过。用同一套检查回测 v10，45 个应当直接命中 `DIRECT` 的样例均未通过，证明能发现旧方案依赖策略组的行为。
- 11:28 最终综合校验 118 项全部通过。纯 IP UDP 探针首次有一次未归属进程，建立套接字后复测两轮通过。保留进程识别这一限制，不扩大到通用端口或共享地址。
- [本轮验证](../outputs/runs/20261212-1117-v11/run.md) · [离线汇报](../outputs/reports/20261212-1117-v11.html)
