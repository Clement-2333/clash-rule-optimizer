---
name: clash-rule-optimizer
description: 智能优化 Clash / Mihomo 内核代理客户端（FlClash、Clash Verge Rev、Mihomo Party、Clash Nyanpasu 等）的分流规则、IPv6 双栈支持、DNS 防泄漏、多订阅融合与节点策略组调度。当用户要求优化 Clash 分流、开启 IPv6、结合广告规则（如 sr_cnip_ad.conf）、合并多订阅或配置自动测速与故障转移策略组时使用。
---

# Clash / Mihomo 分流与多订阅智能配置专家

本技能用于在用户的本机环境下，探测并适配主流 Clash / Mihomo 内核客户端，结合用户实际的订阅节点与套餐情况，完成分流优化、IPv6 双栈配置、去广告及多订阅智能调度。

---

## 核心工作流

### 第一步：探测客户端与现有订阅（先查再问）

1. **识别已安装/运行中的 Clash 类软件与数据目录**（Windows 常见路径，macOS/Linux 按对应 `~/.config` 或 `Application Support` 探测）：
   - **FlClash**：`%APPDATA%\com.follow\clash`（包含 `database.sqlite`、`profiles/*.yaml`、`scripts/*.js`、`shared_preferences.json`、`config.yaml`）
   - **Clash Verge Rev**：`%APPDATA%\io.github.clash-verge-rev.clash-verge-rev`（包含 `profiles.yaml`、`profiles/*.yaml`、`profiles/Script.js` 等）
   - **Mihomo Party**：`%APPDATA%\mihomo-party`（包含 `profile.yaml`、`profiles/*.yaml`、`override/`）
   - **Clash Nyanpasu**：`%APPDATA%\clash-nyanpasu`
2. **提取订阅与节点清单**：
   - 读取各订阅的节点名称、策略组名称，以及（若可用）剩余流量与倍率信息。
   - **安全红线**：禁止在对话或日志中明文回显用户的订阅 URL、Token 或节点密码/UUID。

---

### 第二步：询问用户具体用哪些节点与策略偏好（必做）

在动手修改配置前，使用 `ask_question`（一次一问或分步确认）向用户明确以下决策：

1. **节点选择（核心必问）**：
   - 展示从当前订阅中探测到的节点分类/关键词（如 `2x专线`、`AWS`、`移动优化`、`电信优化`、`原生IP`、`IPv6`、`香港/日本/新加坡/美国` 等）。
   - 让用户确认：
     - **第一顺位主力节点**（放入 `url-test` 自动测速组）；
     - **故障转移兜底节点**（当主力全挂时通过 `fallback` 自动切换的备选节点）；
     - **是否单独拆出「AI / 流媒体」专用组**（如 OpenAI、Claude、Gemini、Netflix、YouTube 优先走低风控/1x 倍率节点，避免高倍率节点双倍扣费）。
2. **多订阅处理方式（若存在多个订阅）**：
   - 各订阅独立通过覆写脚本生效，还是新建一个**独立的融合配置**（保留原订阅可单独手动使用）？
   - 若融合：确认各订阅的优先级（结合剩余流量与倍率），以及同步方式（推荐 `type: file` 直接读取本地订阅 YAML，单订阅更新后融合配置同步读取最新节点）。
3. **IPv6 与分流策略确认**：
   - 是否开启全链路 IPv6（`ipv6: true`、`dns.ipv6: true`、`tun.route-exclude-address` 排除 IPv4/IPv6 私有保留段）。
   - 是否采用高性能二进制 `.mrs` 规则集（`category-ads-all.mrs`、`private.mrs`、`cn.mrs`、`geolocation-!cn.mrs`）替代上万行明文广告规则，并补全精选强代理规则（如 Telegram IPv4/IPv6 网段、Apple CDN 等）。

---

### 第三步：多客户端适配与安全写入

**写入任何文件前，必须先将原配置文件/数据库备份到临时目录（如对话的 `scratch/` 目录）。**

1. **FlClash 适配要点**：
   - 单订阅优化：优先使用 `scripts/*.js`（覆写脚本），在 `database.sqlite` 的 `profiles` 表中绑定 `extend_type = 'script'` 与对应 `script_id`，避免订阅更新覆盖规则。
   - 多订阅融合：创建独立 `type = 'file'` 的本地 Profile YAML，并在 `database.sqlite` 注册；`proxy-providers` 指向其他订阅的本地 YAML 文件，配置 `exclude-filter` 过滤信息节点并添加 `[前缀] ` 防止重名。
   - 注意同步检查 `shared_preferences.json` 中 `vpnProps.ipv6` 与 `patchClashConfig.ipv6`。
2. **Clash Verge Rev / Mihomo Party / Clash Nyanpasu 适配要点**：
   - 单订阅优化：写入全局扩展脚本（Script）或 Merge 覆写配置，使用正则动态匹配节点名，保证订阅更新后自动重新套用。
   - 多订阅融合：创建独立 Local Profile，通过 `proxy-providers` 引入各订阅文件或链接，配合 `url-test` + `fallback` 策略组与 `.mrs` 规则集。
3. **通用 Mihomo 配置最佳实践**：
   - **IPv6 防泄漏 DNS**：`enhanced-mode: fake-ip`、`respect-rules: true`、`default-nameserver` 包含 IPv6 DNS（如 `2400:3200::1`）、`nameserver-policy` 区分 `geosite:cn,private` 与 `geosite:geolocation-!cn`。
   - **TUN 路由保护**：`tun.route-exclude-address` 必须包含 `::1/128`、`fc00::/7`、`fe80::/10`、`ff00::/8` 及 IPv4 私网段，防止 TUN 回环。
   - **策略组空列表保护**：脚本中动态筛选节点时必须校验 `length > 0`，防止空策略组导致内核校验失败。

---

### 第四步：重启通知与手动重连规范（严格执行）

1. **即将重启/关闭前必须先告知用户**：
   - 在执行任何会关闭或重启 Clash 类软件的操作之前，**必须先明确告诉用户即将关闭/重启该软件（会短暂断网）**，然后再进行操作；严禁在未通知的情况下直接强杀进程。
2. **引导用户手动打开并重新连接**：
   - 配置写入并结束旧进程（或完成需要重启的操作）后，**明确要求用户手动打开对应的 Clash 软件界面**，重新开启代理/TUN 开关（或切换到目标配置并刷新应用），以确保内存状态与运行配置（如 `config.yaml`）真正重新生成。
3. **生效核验**：
   - 用户确认已打开并重连后，核对最终生成的运行配置（检查 `.mrs` 规则集文件是否拉取、`rules` 与 `proxy-groups` 是否按预期生效），并给出验证方法（如访问 `ipw.cn` / `test-ipv6.com` 及查看客户端「连接」面板）。
