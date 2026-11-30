"""Detect installed Clash/Mihomo desktop clients and parse their profiles on Windows."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

INFO_NODE_RE = re.compile(
    r"剩余流量|距离下次重置|套餐到期|建议.*更新|如果很少节点可用|官网|过期|重置"
)


@dataclass
class ProfileInfo:
    """Represents a subscription or local profile inside a Clash client."""

    id: str
    label: str
    profile_type: str
    yaml_path: Path
    url: str = ""
    nodes: list[str] = field(default_factory=list)
    used_gb: Optional[float] = None
    total_gb: Optional[float] = None
    remaining_gb: Optional[float] = None

    @property
    def quota_summary(self) -> str:
        if self.total_gb is None or self.remaining_gb is None:
            return ""
        return f"剩余 {self.remaining_gb:.1f} / {self.total_gb:.0f} GB"


@dataclass
class ClientInfo:
    """Represents a detected Clash/Mihomo desktop client."""

    key: str  # flclash | clash_verge_rev | mihomo_party | clash_nyanpasu
    name: str
    data_dir: Path
    process_names: list[str]
    profiles: list[ProfileInfo] = field(default_factory=list)


def _appdata() -> Path:
    return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))


def _read_yaml_nodes(yaml_path: Path) -> list[str]:
    if not yaml_path.exists():
        return []
    try:
        with yaml_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        proxies = data.get("proxies") or []
        return [
            str(p["name"])
            for p in proxies
            if isinstance(p, dict) and p.get("name") and not INFO_NODE_RE.search(str(p["name"]))
        ]
    except Exception:
        return []


def _parse_flclash(data_dir: Path) -> ClientInfo:
    client = ClientInfo(
        key="flclash",
        name="FlClash",
        data_dir=data_dir,
        process_names=["FlClash.exe", "FlClashCore.exe"],
    )
    db_path = data_dir / "database.sqlite"
    if not db_path.exists():
        return client
    try:
        conn = sqlite3.connect(str(db_path))
        rows = conn.execute(
            "SELECT id, label, type, url, subscription_info FROM profiles ORDER BY id DESC"
        ).fetchall()
        conn.close()
    except Exception:
        return client

    for pid, label, ptype, url, sub_info in rows:
        yaml_path = data_dir / "profiles" / f"{pid}.yaml"
        nodes = _read_yaml_nodes(yaml_path)
        used_gb = total_gb = rem_gb = None
        if sub_info:
            try:
                info = json.loads(sub_info)
                up = float(info.get("upload", 0) or 0)
                down = float(info.get("download", 0) or 0)
                total = float(info.get("total", 0) or 0)
                if total > 0:
                    used_gb = (up + down) / (1024 ** 3)
                    total_gb = total / (1024 ** 3)
                    rem_gb = max(0.0, total_gb - used_gb)
            except Exception:
                pass
        client.profiles.append(
            ProfileInfo(
                id=str(pid),
                label=str(label),
                profile_type=str(ptype),
                yaml_path=yaml_path,
                url=str(url or ""),
                nodes=nodes,
                used_gb=used_gb,
                total_gb=total_gb,
                remaining_gb=rem_gb,
            )
        )
    return client


def _parse_yaml_index_client(
    key: str, name: str, data_dir: Path, index_file: str, process_names: list[str]
) -> ClientInfo:
    client = ClientInfo(
        key=key, name=name, data_dir=data_dir, process_names=process_names
    )
    idx_path = data_dir / index_file
    if not idx_path.exists():
        return client
    try:
        with idx_path.open("r", encoding="utf-8") as f:
            idx = yaml.safe_load(f) or {}
        items = idx.get("items") or []
    except Exception:
        return client

    for item in items:
        if not isinstance(item, dict):
            continue
        uid = item.get("uid") or item.get("id")
        file_rel = item.get("file") or (f"{uid}.yaml" if uid else None)
        if not uid or not file_rel:
            continue
        yaml_path = data_dir / "profiles" / file_rel
        if not yaml_path.exists():
            yaml_path = data_dir / file_rel
        nodes = _read_yaml_nodes(yaml_path)
        label = item.get("name") or str(uid)
        ptype = item.get("type") or "remote"
        extra = item.get("extra") or {}
        used_gb = total_gb = rem_gb = None
        if isinstance(extra, dict) and extra.get("total"):
            try:
                up = float(extra.get("upload", 0) or 0)
                down = float(extra.get("download", 0) or 0)
                total = float(extra.get("total", 0) or 0)
                if total > 0:
                    used_gb = (up + down) / (1024 ** 3)
                    total_gb = total / (1024 ** 3)
                    rem_gb = max(0.0, total_gb - used_gb)
            except Exception:
                pass
        client.profiles.append(
            ProfileInfo(
                id=str(uid),
                label=str(label),
                profile_type=str(ptype),
                yaml_path=yaml_path,
                nodes=nodes,
                used_gb=used_gb,
                total_gb=total_gb,
                remaining_gb=rem_gb,
            )
        )
    return client


def detect_clients() -> list[ClientInfo]:
    """Scan standard Windows AppData directories for Clash/Mihomo clients."""
    appdata = _appdata()
    results: list[ClientInfo] = []

    flclash_dir = appdata / "com.follow" / "clash"
    if flclash_dir.exists():
        results.append(_parse_flclash(flclash_dir))

    verge_dir = appdata / "io.github.clash-verge-rev.clash-verge-rev"
    if verge_dir.exists():
        results.append(
            _parse_yaml_index_client(
                "clash_verge_rev",
                "Clash Verge Rev",
                verge_dir,
                "profiles.yaml",
                ["clash-verge.exe", "verge-mihomo.exe"],
            )
        )

    party_dir = appdata / "mihomo-party"
    if party_dir.exists():
        results.append(
            _parse_yaml_index_client(
                "mihomo_party",
                "Mihomo Party",
                party_dir,
                "profile.yaml",
                ["mihomo-party.exe", "mihomo.exe"],
            )
        )

    nyan_dir = appdata / "clash-nyanpasu"
    if nyan_dir.exists():
        results.append(
            _parse_yaml_index_client(
                "clash_nyanpasu",
                "Clash Nyanpasu",
                nyan_dir,
                "profiles.yaml",
                ["clash-nyanpasu.exe", "mihomo.exe"],
            )
        )

    return results


def is_process_running(process_names: list[str]) -> list[str]:
    """Return subset of process_names currently running on Windows."""
    running: list[str] = []
    try:
        out = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            text=True,
            encoding="utf-8",
            errors="ignore",
        )
        lowered = out.lower()
        for name in process_names:
            if f'"{name.lower()}"' in lowered:
                running.append(name)
    except Exception:
        pass
    return running


def stop_processes(process_names: list[str]) -> None:
    """Terminate specified Windows processes."""
    for name in process_names:
        subprocess.run(
            ["taskkill", "/F", "/IM", name],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
