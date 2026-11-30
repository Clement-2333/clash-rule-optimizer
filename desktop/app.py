"""Clash Rule Optimizer - Windows Desktop GUI (CustomTkinter)."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from clash_detector import (
    ClientInfo,
    ProfileInfo,
    detect_clients,
    is_process_running,
    stop_processes,
)
from config_builder import OptimizationOptions, apply_merged_profile

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


I18N = {
    "zh": {
        "title": "Clash Rule Optimizer · 分流与多订阅调度工具",
        "client_lbl": "检测到的客户端：",
        "rescan": "重新扫描",
        "lang_btn": "English",
        "subs_title": "1. 选择要使用的订阅（可多选融合，保留原配置）",
        "no_client": "未检测到支持的 Clash 客户端（FlClash / Verge Rev / Mihomo Party / Nyanpasu）",
        "nodes_title": "2. 勾选具体节点并分配策略组",
        "search_ph": "筛选节点关键词（如：aws / 2x / 移动 / 电信 / IPv6 / 美国）",
        "role_primary": "主力测速 (url-test)",
        "role_fallback": "故障兜底 (fallback)",
        "role_ai": "AI / 流媒体",
        "opts_title": "3. 优化选项与生成",
        "opt_ipv6": "开启 IPv6 双栈（含 TUN 排除）",
        "opt_mrs": "启用 .mrs 高速去广告 + sr_cnip_ad 精选规则",
        "opt_dns": "启用防泄漏 DNS（Fake-IP + 分流解析）",
        "opt_ai": "单独分流 AI / 流媒体（OpenAI / Claude / Netflix 等）",
        "profile_name_lbl": "融合配置名称：",
        "default_profile_name": "智能融合分流配置",
        "apply_btn": "写入配置并应用",
        "select_sub_warn": "请至少勾选一个订阅配置！",
        "select_node_warn": "请至少在「主力测速」中勾选 1 个节点！",
        "restart_title": "即将重启客户端",
        "restart_msg": (
            "检测到 {client} 正在运行（进程：{procs}）。\n\n"
            "写入配置前需要先关闭该软件以防配置被内存状态覆盖（期间会短暂断网）。\n\n"
            "是否确认关闭 {client} 并写入配置？"
        ),
        "done_title": "配置写入成功",
        "done_msg": (
            "已成功为 {client} 生成配置「{name}」：\n{path}\n\n"
            "（原配置已自动备份至 optimizer_backups 目录）\n\n"
            "下一步请务必手动操作：\n"
            "1. 手动重新打开 {client}；\n"
            "2. 在配置列表中选中「{name}」；\n"
            "3. 重新开启系统代理 / TUN 虚拟网卡连接即可生效。"
        ),
    },
    "en": {
        "title": "Clash Rule Optimizer · Routing & Multi-Sub Manager",
        "client_lbl": "Detected Client:",
        "rescan": "Rescan",
        "lang_btn": "中文",
        "subs_title": "1. Select Subscriptions (Multi-select creates an independent merged profile)",
        "no_client": "No supported Clash client detected (FlClash / Verge Rev / Mihomo Party / Nyanpasu)",
        "nodes_title": "2. Pick Nodes & Assign Strategy Groups",
        "search_ph": "Filter nodes (e.g., aws / 2x / IPv6 / US)",
        "role_primary": "Primary (url-test)",
        "role_fallback": "Fallback (backup)",
        "role_ai": "AI / Streaming",
        "opts_title": "3. Optimization Options & Apply",
        "opt_ipv6": "Enable IPv6 Dual-Stack (with TUN exclusions)",
        "opt_mrs": "Enable .mrs Ad-Block + sr_cnip_ad Curated Rules",
        "opt_dns": "Enable Anti-Leak DNS (Fake-IP + Policy)",
        "opt_ai": "Route AI / Streaming separately (OpenAI / Claude / Netflix)",
        "profile_name_lbl": "Profile Name:",
        "default_profile_name": "Smart Merged Profile",
        "apply_btn": "Write & Apply Config",
        "select_sub_warn": "Please select at least one subscription!",
        "select_node_warn": "Please select at least 1 node for Primary (url-test)!",
        "restart_title": "Client Restart Required",
        "restart_msg": (
            "{client} is currently running ({procs}).\n\n"
            "It must be closed before writing configs so in-memory state does not overwrite changes "
            "(network will disconnect briefly).\n\n"
            "Close {client} and apply configuration now?"
        ),
        "done_title": "Configuration Applied",
        "done_msg": (
            "Successfully created \"{name}\" for {client}:\n{path}\n\n"
            "(Original files backed up in optimizer_backups)\n\n"
            "Next Steps (Manual Action Required):\n"
            "1. Manually reopen {client};\n"
            "2. Select \"{name}\" in Profiles;\n"
            "3. Turn on System Proxy / TUN mode to reconnect."
        ),
    },
}


class OptimizerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.lang = "zh"
        self.clients: list[ClientInfo] = []
        self.current_client: ClientInfo | None = None
        self.sub_vars: dict[str, tk.BooleanVar] = {}
        self.node_assignments: dict[str, dict[str, bool]] = {
            "primary": {},
            "fallback": {},
            "ai": {},
        }
        self.active_role = "primary"
        self.node_vars: dict[str, tk.BooleanVar] = {}

        self.geometry("980x720")
        self.minsize(880, 640)
        self._build_ui()
        self._refresh_texts()
        self.scan_clients()

    def t(self, key: str) -> str:
        return I18N[self.lang][key]

    def _build_ui(self) -> None:
        # Top bar
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=14, pady=(12, 6))

        self.lbl_client = ctk.CTkLabel(top, text="")
        self.lbl_client.pack(side="left", padx=(10, 6), pady=8)

        self.client_menu = ctk.CTkOptionMenu(
            top, values=["-"], command=self._on_client_change, width=220
        )
        self.client_menu.pack(side="left", padx=6, pady=8)

        self.btn_rescan = ctk.CTkButton(top, text="", width=90, command=self.scan_clients)
        self.btn_rescan.pack(side="left", padx=6, pady=8)

        self.btn_lang = ctk.CTkButton(
            top, text="", width=80, fg_color="gray30", command=self._toggle_lang
        )
        self.btn_lang.pack(side="right", padx=10, pady=8)

        # Step 1: Subscriptions
        self.subs_frame = ctk.CTkFrame(self)
        self.subs_frame.pack(fill="x", padx=14, pady=6)
        self.lbl_subs = ctk.CTkLabel(self.subs_frame, text="", font=("", 13, "bold"))
        self.lbl_subs.pack(anchor="w", padx=10, pady=(8, 4))
        self.subs_scroll = ctk.CTkScrollableFrame(self.subs_frame, height=85, orientation="horizontal")
        self.subs_scroll.pack(fill="x", padx=10, pady=(0, 8))

        # Step 2: Nodes & Role selector
        self.nodes_frame = ctk.CTkFrame(self)
        self.nodes_frame.pack(fill="both", expand=True, padx=14, pady=6)
        self.lbl_nodes = ctk.CTkLabel(self.nodes_frame, text="", font=("", 13, "bold"))
        self.lbl_nodes.pack(anchor="w", padx=10, pady=(8, 4))

        role_bar = ctk.CTkFrame(self.nodes_frame, fg_color="transparent")
        role_bar.pack(fill="x", padx=10, pady=4)

        self.role_seg = ctk.CTkSegmentedButton(
            role_bar,
            values=["primary", "fallback", "ai"],
            command=self._on_role_change,
        )
        self.role_seg.pack(side="left", padx=(0, 10))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_nodes())
        self.search_entry = ctk.CTkEntry(role_bar, textvariable=self.search_var, width=280)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=4)

        for kw in ["aws", "2x", "移动", "电信", "IPv6"]:
            ctk.CTkButton(
                role_bar,
                text=kw,
                width=52,
                height=26,
                fg_color="gray28",
                command=lambda k=kw: self.search_var.set(k),
            ).pack(side="left", padx=2)
        ctk.CTkButton(
            role_bar,
            text="×",
            width=30,
            height=26,
            fg_color="gray25",
            command=lambda: self.search_var.set(""),
        ).pack(side="left", padx=2)

        self.nodes_scroll = ctk.CTkScrollableFrame(self.nodes_frame)
        self.nodes_scroll.pack(fill="both", expand=True, padx=10, pady=(4, 10))

        # Step 3: Options & Apply
        self.opts_frame = ctk.CTkFrame(self)
        self.opts_frame.pack(fill="x", padx=14, pady=(6, 12))
        self.lbl_opts = ctk.CTkLabel(self.opts_frame, text="", font=("", 13, "bold"))
        self.lbl_opts.pack(anchor="w", padx=10, pady=(8, 4))

        chk_row = ctk.CTkFrame(self.opts_frame, fg_color="transparent")
        chk_row.pack(fill="x", padx=10, pady=2)
        self.var_ipv6 = tk.BooleanVar(value=True)
        self.var_mrs = tk.BooleanVar(value=True)
        self.var_dns = tk.BooleanVar(value=True)
        self.var_ai = tk.BooleanVar(value=True)

        self.chk_ipv6 = ctk.CTkCheckBox(chk_row, text="", variable=self.var_ipv6)
        self.chk_ipv6.grid(row=0, column=0, sticky="w", padx=(0, 20), pady=3)
        self.chk_mrs = ctk.CTkCheckBox(chk_row, text="", variable=self.var_mrs)
        self.chk_mrs.grid(row=0, column=1, sticky="w", pady=3)
        self.chk_dns = ctk.CTkCheckBox(chk_row, text="", variable=self.var_dns)
        self.chk_dns.grid(row=1, column=0, sticky="w", padx=(0, 20), pady=3)
        self.chk_ai = ctk.CTkCheckBox(chk_row, text="", variable=self.var_ai)
        self.chk_ai.grid(row=1, column=1, sticky="w", pady=3)

        bottom_row = ctk.CTkFrame(self.opts_frame, fg_color="transparent")
        bottom_row.pack(fill="x", padx=10, pady=(6, 10))
        self.lbl_pname = ctk.CTkLabel(bottom_row, text="")
        self.lbl_pname.pack(side="left", padx=(0, 6))
        self.pname_var = tk.StringVar(value=self.t("default_profile_name"))
        self.entry_pname = ctk.CTkEntry(bottom_row, textvariable=self.pname_var, width=220)
        self.entry_pname.pack(side="left", padx=4)

        self.btn_apply = ctk.CTkButton(
            bottom_row, text="", height=36, font=("", 13, "bold"), command=self._apply
        )
        self.btn_apply.pack(side="right", padx=4)

    def _toggle_lang(self) -> None:
        self.lang = "en" if self.lang == "zh" else "zh"
        self._refresh_texts()

    def _refresh_texts(self) -> None:
        self.title(self.t("title"))
        self.lbl_client.configure(text=self.t("client_lbl"))
        self.btn_rescan.configure(text=self.t("rescan"))
        self.btn_lang.configure(text=self.t("lang_btn"))
        self.lbl_subs.configure(text=self.t("subs_title"))
        self.lbl_nodes.configure(text=self.t("nodes_title"))
        self.search_entry.configure(placeholder_text=self.t("search_ph"))
        self.lbl_opts.configure(text=self.t("opts_title"))
        self.chk_ipv6.configure(text=self.t("opt_ipv6"))
        self.chk_mrs.configure(text=self.t("opt_mrs"))
        self.chk_dns.configure(text=self.t("opt_dns"))
        self.chk_ai.configure(text=self.t("opt_ai"))
        self.lbl_pname.configure(text=self.t("profile_name_lbl"))
        self.btn_apply.configure(text=self.t("apply_btn"))

        role_labels = [self.t("role_primary"), self.t("role_fallback"), self.t("role_ai")]
        self.role_seg.configure(values=role_labels)
        idx = {"primary": 0, "fallback": 1, "ai": 2}[self.active_role]
        self.role_seg.set(role_labels[idx])

    def _on_role_change(self, selected_label: str) -> None:
        if selected_label == self.t("role_primary"):
            self.active_role = "primary"
        elif selected_label == self.t("role_fallback"):
            self.active_role = "fallback"
        else:
            self.active_role = "ai"
        self._render_nodes()

    def scan_clients(self) -> None:
        self.clients = detect_clients()
        if not self.clients:
            self.client_menu.configure(values=[self.t("no_client")])
            self.client_menu.set(self.t("no_client"))
            self.current_client = None
            self._render_subs()
            return
        names = [f"{c.name} ({len(c.profiles)})" for c in self.clients]
        self.client_menu.configure(values=names)
        self.client_menu.set(names[0])
        self._on_client_change(names[0])

    def _on_client_change(self, selected: str) -> None:
        for c in self.clients:
            if selected.startswith(c.name):
                self.current_client = c
                break
        self.sub_vars.clear()
        self.node_assignments = {"primary": {}, "fallback": {}, "ai": {}}
        self._render_subs()
        self._render_nodes()

    def _render_subs(self) -> None:
        for w in self.subs_scroll.winfo_children():
            w.destroy()
        if not self.current_client:
            return
        for prof in self.current_client.profiles:
            var = self.sub_vars.setdefault(prof.id, tk.BooleanVar(value=True))
            quota = f" [{prof.quota_summary}]" if prof.quota_summary else ""
            cb = ctk.CTkCheckBox(
                self.subs_scroll,
                text=f"{prof.label} ({len(prof.nodes)}){quota}",
                variable=var,
                command=self._render_nodes,
            )
            cb.pack(side="left", padx=10, pady=6)

    def _selected_profiles(self) -> list[ProfileInfo]:
        if not self.current_client:
            return []
        return [
            p
            for p in self.current_client.profiles
            if self.sub_vars.get(p.id, tk.BooleanVar(value=False)).get()
        ]

    def _all_candidate_nodes(self) -> list[str]:
        nodes: list[str] = []
        for prof in self._selected_profiles():
            for n in prof.nodes:
                nodes.append(f"[{prof.label}] {n}")
        return nodes

    def _render_nodes(self) -> None:
        for w in self.nodes_scroll.winfo_children():
            w.destroy()
        self.node_vars.clear()

        query = self.search_var.get().strip().lower()
        role_map = self.node_assignments[self.active_role]

        row_idx = 0
        col_idx = 0
        for full_name in self._all_candidate_nodes():
            if query and query not in full_name.lower():
                continue
            var = tk.BooleanVar(value=role_map.get(full_name, False))
            self.node_vars[full_name] = var

            def _on_toggle(name: str = full_name, v: tk.BooleanVar = var) -> None:
                self.node_assignments[self.active_role][name] = v.get()

            cb = ctk.CTkCheckBox(
                self.nodes_scroll, text=full_name, variable=var, command=_on_toggle
            )
            cb.grid(row=row_idx, column=col_idx, sticky="w", padx=8, pady=4)
            col_idx += 1
            if col_idx >= 3:
                col_idx = 0
                row_idx += 1

    def _apply(self) -> None:
        if not self.current_client:
            return
        profs = self._selected_profiles()
        if not profs:
            messagebox.showwarning(self.t("title"), self.t("select_sub_warn"))
            return

        primary = [k for k, v in self.node_assignments["primary"].items() if v]
        fallback = [k for k, v in self.node_assignments["fallback"].items() if v]
        ai = [k for k, v in self.node_assignments["ai"].items() if v]

        if not primary:
            messagebox.showwarning(self.t("title"), self.t("select_node_warn"))
            return

        # Mandatory pre-restart notification before closing running Clash client
        running = is_process_running(self.current_client.process_names)
        if running:
            ok = messagebox.askyesno(
                self.t("restart_title"),
                self.t("restart_msg").format(
                    client=self.current_client.name, procs=", ".join(running)
                ),
            )
            if not ok:
                return
            stop_processes(self.current_client.process_names)

        opts = OptimizationOptions(
            enable_ipv6=self.var_ipv6.get(),
            enable_mrs_ads=self.var_mrs.get(),
            enable_anti_leak_dns=self.var_dns.get(),
            enable_ai_group=self.var_ai.get(),
            merged_profile_name=self.pname_var.get().strip() or self.t("default_profile_name"),
            primary_nodes=primary,
            fallback_nodes=fallback,
            ai_nodes=ai,
        )
        out_path = apply_merged_profile(self.current_client, profs, opts)

        messagebox.showinfo(
            self.t("done_title"),
            self.t("done_msg").format(
                client=self.current_client.name,
                name=opts.merged_profile_name,
                path=str(out_path),
            ),
        )


if __name__ == "__main__":
    app = OptimizerApp()
    app.mainloop()
