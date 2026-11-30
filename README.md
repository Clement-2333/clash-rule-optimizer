# Clash Rule Optimizer

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

An AI agent skill (`SKILL.md`) for **Mihomo / Clash Meta** proxy clients (**FlClash**, **Clash Verge Rev**, **Mihomo Party**, **Clash Nyanpasu**, etc.). It automatically inspects your local client and subscriptions, interviews you about node preferences and traffic quotas, and configures IPv6 dual-stack routing, anti-leak DNS, binary `.mrs` ad-blocking rulesets, and multi-subscription `url-test` + `fallback` scheduling.

---

## Features

- **Multi-Client Support**: Works with **FlClash**, **Clash Verge Rev**, **Mihomo Party**, and **Clash Nyanpasu**.
- **Interactive Node & Quota Planning**: Inspects your existing subscriptions/nodes first, asks which nodes to prioritize (e.g., `url-test` primary vs `fallback` backup), and separates **AI / Streaming** traffic from high-multiplier nodes.
- **IPv6 Dual-Stack & Anti-Leak DNS**: Enables `ipv6: true`, `dns.ipv6: true`, `fake-ip`, `nameserver-policy`, and `tun.route-exclude-address` for IPv4/IPv6 private ranges.
- **High-Performance `.mrs` Rulesets**: Replaces bloated plaintext ad-blocking lists (such as 50k+ line `.conf` files) with native Mihomo binary `.mrs` rulesets (`category-ads-all.mrs`, `private.mrs`, `cn.mrs`, `geolocation-!cn.mrs`).
- **Multi-Subscription Fusion**: Merges multiple subscriptions via `proxy-providers` (`type: file` or `http`) into a standalone profile without breaking your ability to update or use individual subscriptions.
- **Safe Restart Protocol**: Always backs up existing configs/databases before editing, notifies you before restarting any Clash client, and prompts you to manually reopen and reconnect.

---

## Installation

### Option 1: Clone into your Agent Skills directory
```bash
git clone https://github.com/Clement-2333/clash-rule-optimizer.git ~/.gemini/config/skills/clash-rule-optimizer
```
*(On Windows PowerShell:)*
```powershell
git clone https://github.com/Clement-2333/clash-rule-optimizer.git "$env:USERPROFILE\.gemini\config\skills\clash-rule-optimizer"
```

### Option 2: Manual Download
Download `SKILL.md` and place it at:
- `~/.gemini/config/skills/clash-rule-optimizer/SKILL.md` (or `~/.agents/skills/clash-rule-optimizer/SKILL.md`)

---

## Usage

Simply ask your AI assistant in natural language, for example:
- *"Optimize my FlClash routing rules with IPv6 support and ad-blocking."*
- *"Merge my two Clash subscriptions, prioritize subscription B, and set up automatic fallback."*
- *"Configure Clash Verge Rev so AI/streaming traffic uses US/native nodes and domestic traffic goes direct."*

The agent will:
1. Detect your installed Clash client and existing subscription profiles (without exposing your subscription URLs or tokens).
2. Ask which nodes/regions to use as primary, fallback, and AI/streaming groups.
3. Back up your current configuration, apply the override script or merged profile, notify you before any restart, and guide you to reconnect and verify.

---

## Windows Desktop App (`desktop/`)

A standalone Windows GUI (`ClashRuleOptimizer.exe`, built with `CustomTkinter` + `PyInstaller`) is included in [`desktop/`](desktop/):
- Auto-detects **FlClash**, **Clash Verge Rev**, **Mihomo Party**, and **Clash Nyanpasu**, along with your subscriptions and remaining traffic quotas.
- Lets you interactively pick nodes for **Primary (`url-test`)**, **Fallback (`fallback`)**, and **AI / Streaming** groups.
- Automatically backs up existing configs and notifies you before restarting any running Clash client.

### Run from source or build `.exe`
```powershell
cd desktop
pip install -r requirements.txt
python app.py
# Or build a single-file ClashRuleOptimizer.exe:
.\build_exe.ps1
```
You can also download prebuilt Windows `.exe` artifacts from the **Actions** tab (`.github/workflows/build-windows.yml`).
