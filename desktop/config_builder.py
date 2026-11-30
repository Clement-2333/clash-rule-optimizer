"""Build and apply Mihomo/Clash rules, IPv6, DNS, and multi-subscription configs."""

from __future__ import annotations

import datetime
import json
import shutil
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

from clash_detector import ClientInfo, ProfileInfo

TEST_URL = "https://www.gstatic.com/generate_204"
EXCLUDE_FILTER = "剩余流量|距离下次重置|套餐到期|建议.*更新|如果很少节点可用|官网|过期|重置"

MRS_RULE_PROVIDERS = {
    "ads": {
        "type": "http",
        "behavior": "domain",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/category-ads-all.mrs",
        "path": "./ruleset/category-ads-all.mrs",
    },
    "private_domain": {
        "type": "http",
        "behavior": "domain",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/private.mrs",
        "path": "./ruleset/private.mrs",
    },
    "private_ip": {
        "type": "http",
        "behavior": "ipcidr",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geoip/private.mrs",
        "path": "./ruleset/private_ip.mrs",
    },
    "geolocation-!cn": {
        "type": "http",
        "behavior": "domain",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/geolocation-!cn.mrs",
        "path": "./ruleset/geolocation-!cn.mrs",
    },
    "cn_domain": {
        "type": "http",
        "behavior": "domain",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geosite/cn.mrs",
        "path": "./ruleset/cn.mrs",
    },
    "cn_ip": {
        "type": "http",
        "behavior": "ipcidr",
        "format": "mrs",
        "interval": 86400,
        "url": "https://testingcf.jsdelivr.net/gh/MetaCubeX/meta-rules-dat@meta/geo/geoip/cn.mrs",
        "path": "./ruleset/cn_ip.mrs",
    },
}

AI_STREAMING_DOMAINS = [
    "openai.com",
    "chatgpt.com",
    "oaistatic.com",
    "oaiusercontent.com",
    "anthropic.com",
    "claude.ai",
    "gemini.google.com",
    "generativelanguage.googleapis.com",
    "aistudio.google.com",
    "perplexity.ai",
    "netflix.com",
    "nflxvideo.net",
    "disneyplus.com",
    "youtube.com",
    "googlevideo.com",
]


@dataclass
class OptimizationOptions:
    enable_ipv6: bool = True
    enable_mrs_ads: bool = True
    enable_anti_leak_dns: bool = True
    enable_ai_group: bool = True
    merged_profile_name: str = "智能融合分流配置"
    primary_nodes: list[str] = None  # type: ignore[assignment]
    fallback_nodes: list[str] = None  # type: ignore[assignment]
    ai_nodes: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.primary_nodes = self.primary_nodes or []
        self.fallback_nodes = self.fallback_nodes or []
        self.ai_nodes = self.ai_nodes or []


def backup_client_files(client: ClientInfo) -> Path:
    """Create a timestamped backup of key config/database files."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = client.data_dir / "optimizer_backups" / ts
    backup_dir.mkdir(parents=True, exist_ok=True)
    for fname in ["database.sqlite", "shared_preferences.json", "profiles.yaml", "profile.yaml"]:
        src = client.data_dir / fname
        if src.exists():
            shutil.copy2(src, backup_dir / fname)
    return backup_dir


def build_dns_block(enable_ipv6: bool) -> dict:
    return {
        "enable": True,
        "listen": "0.0.0.0:1053",
        "ipv6": enable_ipv6,
        "enhanced-mode": "fake-ip",
        "fake-ip-range": "198.18.0.1/16",
        "respect-rules": True,
        "fake-ip-filter": [
            "*.lan",
            "*.local",
            "localhost.ptlogin2.qq.com",
            "+.stun.*.*",
            "+.stun.*.*.*",
            "time.*.com",
            "ntp.*.com",
            "+.ntp.org",
            "+.msftconnecttest.com",
            "+.msftncsi.com",
        ],
        "default-nameserver": (
            ["223.5.5.5", "119.29.29.29", "2400:3200::1"]
            if enable_ipv6
            else ["223.5.5.5", "119.29.29.29"]
        ),
        "proxy-server-nameserver": [
            "https://dns.alidns.com/dns-query",
            "https://doh.pub/dns-query",
        ],
        "nameserver": [
            "https://dns.alidns.com/dns-query",
            "https://doh.pub/dns-query",
        ],
        "nameserver-policy": {
            "geosite:cn,private": [
                "https://dns.alidns.com/dns-query",
                "https://doh.pub/dns-query",
            ],
            "geosite:geolocation-!cn": [
                "https://dns.google/dns-query",
                "https://cloudflare-dns.com/dns-query",
            ],
        },
    }


def build_tun_block(enable_ipv6: bool) -> dict:
    excludes = [
        "10.0.0.0/8",
        "100.64.0.0/10",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
        "192.168.0.0/16",
    ]
    if enable_ipv6:
        excludes.extend(["::1/128", "fc00::/7", "fe80::/10", "ff00::/8"])
    return {
        "enable": True,
        "stack": "mixed",
        "auto-route": True,
        "auto-detect-interface": True,
        "dns-hijack": ["any:53", "tcp://any:53"],
        "route-exclude-address": excludes,
    }


def build_rules(main_group: str, ai_group: Optional[str], opts: OptimizationOptions) -> list[str]:
    rules: list[str] = [
        "RULE-SET,private_domain,DIRECT,no-resolve",
        "RULE-SET,private_ip,DIRECT,no-resolve",
        "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,100.64.0.0/10,DIRECT,no-resolve",
        "IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
        "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
    ]
    if opts.enable_ipv6:
        rules.extend([
            "IP-CIDR6,::1/128,DIRECT,no-resolve",
            "IP-CIDR6,fc00::/7,DIRECT,no-resolve",
            "IP-CIDR6,fe80::/10,DIRECT,no-resolve",
            "IP-CIDR6,ff00::/8,DIRECT,no-resolve",
        ])

    rules.extend([
        "DOMAIN-SUFFIX,edu.cn,DIRECT",
        "DOMAIN-SUFFIX,chaoxing.com,DIRECT",
        "DOMAIN-SUFFIX,weixin.qq.com,DIRECT",
        "DOMAIN-SUFFIX,qq.com,DIRECT",
        "DOMAIN-SUFFIX,bilibili.com,DIRECT",
        "DOMAIN-SUFFIX,hdslb.com,DIRECT",
        "DOMAIN-SUFFIX,msftconnecttest.com,DIRECT",
        "DOMAIN-SUFFIX,msftncsi.com,DIRECT",
        "DOMAIN-SUFFIX,windowsupdate.com,DIRECT",
        "DOMAIN-SUFFIX,onedrive.com,DIRECT",
        "DOMAIN-SUFFIX,steamcontent.com,DIRECT",
    ])

    if opts.enable_mrs_ads:
        rules.extend([
            "RULE-SET,ads,REJECT",
            "DOMAIN,api.ip.sb,REJECT",
            "DOMAIN,ipapi.co,REJECT",
            "DOMAIN,api.ipapi.is,REJECT",
            "DOMAIN,ipwho.is,REJECT",
        ])

    if ai_group and opts.enable_ai_group and opts.ai_nodes:
        for d in AI_STREAMING_DOMAINS:
            rules.append(f"DOMAIN-SUFFIX,{d},{ai_group}")

    # sr_cnip_ad.conf curated proxy rules
    rules.extend([
        f"DOMAIN-SUFFIX,ampproject.org,{main_group}",
        f"DOMAIN-SUFFIX,raw.githubusercontent.com,{main_group}",
        f"DOMAIN-SUFFIX,tedcdn.com,{main_group}",
        f"DOMAIN-SUFFIX,disquscdn.com,{main_group}",
        f"DOMAIN-SUFFIX,t.me,{main_group}",
        f"DOMAIN-SUFFIX,tdesktop.com,{main_group}",
        f"DOMAIN-SUFFIX,telegra.ph,{main_group}",
        f"DOMAIN-SUFFIX,telegram.me,{main_group}",
        f"DOMAIN-SUFFIX,telegram.org,{main_group}",
        f"DOMAIN-SUFFIX,telesco.pe,{main_group}",
        f"IP-CIDR,91.108.4.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.108.8.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.108.12.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.108.16.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.108.20.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.108.56.0/22,{main_group},no-resolve",
        f"IP-CIDR,91.105.192.0/23,{main_group},no-resolve",
        f"IP-CIDR,149.154.160.0/20,{main_group},no-resolve",
        f"IP-CIDR,185.76.151.0/24,{main_group},no-resolve",
        f"IP-CIDR6,2001:b28:f23c::/48,{main_group},no-resolve",
        f"IP-CIDR6,2001:b28:f23d::/48,{main_group},no-resolve",
        f"IP-CIDR6,2001:b28:f23f::/48,{main_group},no-resolve",
        f"IP-CIDR6,2001:67c:4e8::/48,{main_group},no-resolve",
        f"IP-CIDR6,2a0a:f280::/32,{main_group},no-resolve",
        f"IP-CIDR,74.125.0.0/16,{main_group},no-resolve",
        f"IP-CIDR,18.194.0.0/15,{main_group},no-resolve",
        f"IP-CIDR,34.224.0.0/12,{main_group},no-resolve",
        f"RULE-SET,geolocation-!cn,{main_group},no-resolve",
        "RULE-SET,cn_domain,DIRECT,no-resolve",
        "RULE-SET,cn_ip,DIRECT",
        f"MATCH,{main_group}",
    ])
    return rules


def generate_merged_profile_dict(
    profiles: list[ProfileInfo],
    opts: OptimizationOptions,
) -> dict:
    """Build a standalone merged Mihomo YAML dict using proxy-providers (type: file)."""
    providers: dict[str, dict] = {}
    provider_names: list[str] = []

    for idx, prof in enumerate(profiles, start=1):
        pname = f"sub_{idx}"
        provider_names.append(pname)
        if prof.url:
            providers[pname] = {
                "type": "http",
                "url": prof.url,
                "path": f"./providers/{pname}.yaml",
                "interval": 43200,
                "exclude-filter": EXCLUDE_FILTER,
                "override": {"additional-prefix": f"[{prof.label}] "},
                "health-check": {
                    "enable": True,
                    "url": TEST_URL,
                    "interval": 180,
                    "lazy": True,
                },
            }
        else:
            providers[pname] = {
                "type": "file",
                "path": str(prof.yaml_path),
                "interval": 3600,
                "exclude-filter": EXCLUDE_FILTER,
                "override": {"additional-prefix": f"[{prof.label}] "},
                "health-check": {
                    "enable": True,
                    "url": TEST_URL,
                    "interval": 180,
                    "lazy": True,
                },
            }

    main_group = "🚀 主力选择"
    fallback_group = "🛡️ 智能故障转移"
    primary_group = "⚡ 主力测速"
    backup_group = "🚀 备选兜底"
    ai_group = "🤖 AI与流媒体"
    ai_test_group = "⚡ AI/原生优选"

    proxy_groups: list[dict] = []
    main_proxies = [fallback_group, primary_group]

    if opts.fallback_nodes:
        main_proxies.append(backup_group)
    for idx, prof in enumerate(profiles, start=1):
        main_proxies.append(f"📦 {prof.label}")

    proxy_groups.append({"name": main_group, "type": "select", "proxies": main_proxies})

    if opts.enable_ai_group and opts.ai_nodes:
        proxy_groups.append(
            {
                "name": ai_group,
                "type": "select",
                "proxies": [ai_test_group, main_group]
                + [f"📦 {p.label}" for p in profiles],
            }
        )

    fallback_targets = [primary_group]
    if opts.fallback_nodes:
        fallback_targets.append(backup_group)

    proxy_groups.append(
        {
            "name": fallback_group,
            "type": "fallback",
            "proxies": fallback_targets,
            "url": TEST_URL,
            "interval": 180,
            "lazy": True,
        }
    )
    proxy_groups.append(
        {
            "name": primary_group,
            "type": "url-test",
            "proxies": opts.primary_nodes,
            "url": TEST_URL,
            "interval": 180,
            "tolerance": 50,
            "lazy": True,
        }
    )

    if opts.fallback_nodes:
        proxy_groups.append(
            {
                "name": backup_group,
                "type": "url-test",
                "proxies": opts.fallback_nodes,
                "url": TEST_URL,
                "interval": 180,
                "tolerance": 50,
                "lazy": True,
            }
        )

    if opts.enable_ai_group and opts.ai_nodes:
        proxy_groups.append(
            {
                "name": ai_test_group,
                "type": "url-test",
                "proxies": opts.ai_nodes,
                "url": TEST_URL,
                "interval": 180,
                "tolerance": 50,
                "lazy": True,
            }
        )

    for idx, prof in enumerate(profiles, start=1):
        proxy_groups.append(
            {
                "name": f"📦 {prof.label}",
                "type": "select",
                "use": [f"sub_{idx}"],
            }
        )

    data: dict = {
        "ipv6": opts.enable_ipv6,
        "find-process-mode": "always",
        "tun": build_tun_block(opts.enable_ipv6),
        "proxy-providers": providers,
        "proxy-groups": proxy_groups,
        "rule-providers": MRS_RULE_PROVIDERS,
        "rules": build_rules(main_group, ai_group if opts.ai_nodes else None, opts),
    }
    if opts.enable_anti_leak_dns:
        data["dns"] = build_dns_block(opts.enable_ipv6)
    return data


def apply_merged_profile(
    client: ClientInfo, profiles: list[ProfileInfo], opts: OptimizationOptions
) -> Path:
    """Write a standalone merged profile into the target Clash client."""
    backup_client_files(client)
    data = generate_merged_profile_dict(profiles, opts)

    if client.key == "flclash":
        profile_id = int(time.time() * 1000) * 1000
        yaml_path = client.data_dir / "profiles" / f"{profile_id}.yaml"
        yaml_path.parent.mkdir(parents=True, exist_ok=True)
        with yaml_path.open("w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)

        db_path = client.data_dir / "database.sqlite"
        conn = sqlite3.connect(str(db_path))
        now_ms = int(time.time() * 1000)
        conn.execute(
            """
            INSERT INTO profiles
            (id, type, label, current_group_name, url, age_secret_key, last_update_date,
             extend_type, script_id, match_target, auto_update_duration_millis,
             subscription_info, auto_update, selected_map, unfold_set, "order", overrides)
            VALUES (?, 'file', ?, '🚀 主力选择', '', NULL, ?, 'standard', NULL, NULL,
                    86400000, NULL, 0, '{}', '[]', NULL, NULL)
            """,
            (profile_id, opts.merged_profile_name, now_ms),
        )
        conn.commit()
        conn.close()

        sp_path = client.data_dir / "shared_preferences.json"
        if sp_path.exists() and opts.enable_ipv6:
            with sp_path.open("r", encoding="utf-8") as f:
                sp = json.load(f)
            cfg = json.loads(sp["flutter.config"])
            cfg.setdefault("vpnProps", {})["ipv6"] = True
            cfg.setdefault("patchClashConfig", {})["ipv6"] = True
            sp["flutter.config"] = json.dumps(cfg, ensure_ascii=False, separators=(",", ":"))
            with sp_path.open("w", encoding="utf-8") as f:
                json.dump(sp, f, ensure_ascii=False)
        return yaml_path

    # Clash Verge Rev / Mihomo Party / Clash Nyanpasu
    uid = f"opt_{int(time.time())}"
    yaml_path = client.data_dir / "profiles" / f"{uid}.yaml"
    yaml_path.parent.mkdir(parents=True, exist_ok=True)
    with yaml_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)

    idx_name = "profile.yaml" if client.key == "mihomo_party" else "profiles.yaml"
    idx_path = client.data_dir / idx_name
    if idx_path.exists():
        with idx_path.open("r", encoding="utf-8") as f:
            idx = yaml.safe_load(f) or {}
        items = idx.setdefault("items", [])
        items.append(
            {
                "uid": uid,
                "type": "local",
                "name": opts.merged_profile_name,
                "file": f"{uid}.yaml",
                "updated": int(time.time()),
            }
        )
        with idx_path.open("w", encoding="utf-8") as f:
            yaml.safe_dump(idx, f, allow_unicode=True, sort_keys=False)
    return yaml_path
