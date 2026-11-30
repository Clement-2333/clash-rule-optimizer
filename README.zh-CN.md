# Clash Rule Optimizer（Clash / Mihomo 分流与多订阅智能配置技能）

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

一个面向 **Mihomo / Clash Meta** 内核代理客户端（**FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** 等）的 AI Agent 技能（`SKILL.md`）。它会自动探测你本机的客户端与订阅节点，询问你的节点偏好与套餐余量后，为你配置 **IPv6 双栈分流**、**防泄漏 DNS**、**高性能 `.mrs` 去广告规则集** 以及 **多订阅 `url-test` + `fallback` 智能调度**。

---

## 核心特性

- **多客户端适配**：支持 **FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu**。
- **先查节点、再问需求**：自动读取现有订阅里的节点与套餐信息，引导你确认主力节点、故障转移兜底节点，以及是否单独拆分 **AI / 流媒体** 组（避开高倍率节点双倍扣费与风控地区）。
- **IPv6 双栈与 DNS 防泄漏**：自动开启 `ipv6: true`、`dns.ipv6: true`、`fake-ip`、`nameserver-policy`，并在 `tun.route-exclude-address` 中排除 IPv4/IPv6 内网与保留段。
- **高性能 `.mrs` 二进制规则集**：用 Mihomo 原生 `.mrs` 规则集（`category-ads-all.mrs`、`private.mrs`、`cn.mrs`、`geolocation-!cn.mrs`）替代数万行明文广告规则（如 `sr_cnip_ad.conf`），兼顾低内存与高精度。
- **多订阅融合与独立共存**：支持通过 `proxy-providers` 创建独立的融合配置，同时完整保留原有订阅，支持单独手动切换与联动更新。
- **安全备份与重启提示**：写入前自动备份原配置/数据库；即将关闭或重启 Clash 类软件前会先明确告知用户，并引导用户手动重新打开与连接。

---

## 安装方法

### 方式一：直接克隆到 Skills 目录
```bash
git clone https://github.com/Clement-2333/clash-rule-optimizer.git ~/.gemini/config/skills/clash-rule-optimizer
```
**Windows PowerShell：**
```powershell
git clone https://github.com/Clement-2333/clash-rule-optimizer.git "$env:USERPROFILE\.gemini\config\skills\clash-rule-optimizer"
```

### 方式二：手动放置
下载仓库中的 `SKILL.md`，放到你的 Agent Skills 目录中：
- `~/.gemini/config/skills/clash-rule-optimizer/SKILL.md`（或 `~/.agents/skills/clash-rule-optimizer/SKILL.md`）

---

## 使用方法

在支持该 Skill 的 AI 助手中直接用自然语言提问即可，例如：
- “帮我优化一下 FlClash 的分流规则，开启 IPv6 和去广告。”
- “我有两个机场订阅，帮我合并成一个配置，优先用 A，A 挂了自动切 B。”
- “帮我把 Clash Verge Rev 的 AI 和流媒体单独分流到美国/原生节点。”

AI 会按以下流程执行：
1. 自动探测本地安装的 Clash 客户端与订阅节点（绝不回显订阅链接或 Token）。
2. 询问你具体希望使用的主力节点、备选兜底节点和业务分流偏好。
3. 备份原配置后写入覆写脚本或融合配置；如需重启客户端会提前通知你，并在完成后引导你手动打开软件重连与验证。

---

## Windows 桌面版软件（`desktop/`）

仓库 [`desktop/`](desktop/) 目录中已包含可独立打包运行的 Windows 桌面图形界面程序（基于 `CustomTkinter` + `PyInstaller`）：
- 自动扫描本机的 **FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** 与现有订阅（含剩余流量展示）。
- 可视化勾选分配 **主力测速（`url-test`）**、**故障兜底（`fallback`）** 与 **AI / 流媒体** 节点，一键开关 IPv6 与 `.mrs` 去广告规则。
- 写入前自动备份原配置；关闭/重启客户端前会先弹窗提示，并引导手动重连。

### 源码运行或打包 `.exe`
```powershell
cd desktop
pip install -r requirements.txt
python app.py
# 或一键打包单文件 ClashRuleOptimizer.exe：
.\build_exe.ps1
```
也可以在 GitHub 仓库的 **Actions** 页面直接下载自动构建的 Windows `.exe` 产物（由 `.github/workflows/build-windows.yml` 生成）。
