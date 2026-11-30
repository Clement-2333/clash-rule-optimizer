# Clash Rule Optimizer（Clash / Mihomo ルール・マルチサブスクリプション最適化スキル）

[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

**Mihomo / Clash Meta** ベースのクライアント（**FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** など）向けの AI エージェントスキル（`SKILL.md`）です。ローカルのクライアントとサブスクリプションを自動検出し、利用したいノードや残量を確認した上で、**IPv6 デュアルスタック**、**DNS リーク対策**、**バイナリ `.mrs` 広告ブロックルール**、**マルチサブスクリプション統合（`url-test` + `fallback`）** を自動構成します。

---

## 主な機能

- **マルチクライアント対応**：**FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** に対応。
- **対話型ノード・優先度設計**：現在のノード一覧を確認した上で、メインノード（`url-test`）、バックアップノード（`fallback`）、**AI / ストリーミング専用グループ**の割り当てを対話で確認して構築します。
- **IPv6 デュアルスタック & DNS リーク防止**：`ipv6: true`、`dns.ipv6: true`、`fake-ip`、`nameserver-policy`、および `tun.route-exclude-address` によるプライベート IPv4/IPv6 アドレスの除外を設定します。
- **高速 `.mrs` ルールセット**：数万行のテキスト広告ルールを Mihomo ネイティブの `.mrs` バイナリルールセット（`category-ads-all.mrs`、`private.mrs`、`cn.mrs`、`geolocation-!cn.mrs`）に置き換えます。
- **マルチサブスクリプション統合**：元の個別プロファイルを壊さずに、`proxy-providers` を使って独立した統合プロファイルを作成できます。
- **安全なバックアップと再起動通知**：変更前に必ずバックアップを作成し、クライアントの再起動前にはユーザーへ事前通知し、手動での再起動・再接続を案内します。

---

## インストール

```bash
git clone https://github.com/Clement-2333/clash-rule-optimizer.git ~/.gemini/config/skills/clash-rule-optimizer
```
**Windows PowerShell：**
```powershell
git clone https://github.com/Clement-2333/clash-rule-optimizer.git "$env:USERPROFILE\.gemini\config\skills\clash-rule-optimizer"
```

---

## 使い方

AI エージェントに自然言語で依頼してください：
- 「FlClash のルーティングルールを最適化して、IPv6 と広告ブロックを有効にして。」
- 「2つのサブスクリプションを統合し、優先順位と自動フェイルオーバーを設定して。」

---

## Windows デスクトップアプリ（`desktop/`）

[`desktop/`](desktop/) に Windows 向けのスタンドアロン GUI アプリ（`CustomTkinter` + `PyInstaller`）を同梱しています：
- **FlClash**、**Clash Verge Rev**、**Mihomo Party**、**Clash Nyanpasu** とサブスクリプション（残量表示対応）を自動検出。
- **メイン（`url-test`）**、**フェイルオーバー（`fallback`）**、**AI / ストリーミング** 用のノードを GUI で選択可能。
- 設定変更前に自動バックアップを作成し、クライアント再起動前に事前通知を行います。

### ソースから実行 / `.exe` ビルド
```powershell
cd desktop
pip install -r requirements.txt
python app.py
# 単一実行ファイル ClashRuleOptimizer.exe をビルド：
.\build_exe.ps1
```
GitHub リポジトリの **Actions** タブからもビルド済みの Windows `.exe`（`.github/workflows/build-windows.yml`）をダウンロードできます。
