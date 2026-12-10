#!/usr/bin/env python3
"""agent-hub 同步工具：收集 skill/MCP、渲染各端配置、保护 agent 定义变更。"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
HOME = Path.home()
SKILLS = HUB / "skills"
MCP_DIR = HUB / "mcp"
REGISTRY = MCP_DIR / "registry.json"
INVENTORY = MCP_DIR / "inventory.json"
INDEX = HUB / "INDEX.md"
PENDING = HUB / "pending"
LOCAL_EXCLUSIONS = HUB / "local" / "definition-exclusions.json"
MANAGED_START = "# >>> agent-hub managed >>>"
MANAGED_END = "# <<< agent-hub managed <<<"
WB_MARKER = "<!-- agent-hub-managed -->"
SKIP_MCP = {"node_repl", "chrome-devtools-plugin"}
SECRET_RE = re.compile(r"token|key|secret|password|passwd|authorization|credential|cookie|login|access|apikey|api_key", re.I)


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def run_git(*args: str, check: bool = True) -> str:
    p = subprocess.run(["git", "-C", str(HUB), *args], text=True, capture_output=True)
    if check and p.returncode:
        raise RuntimeError(f"git {args} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def commit_push(message: str, paths: list[str] | None = None) -> bool:
    if paths:
        run_git("add", "--", *paths)
    else:
        run_git("add", "-A")
    if not run_git("diff", "--cached", "--name-only"):
        print("[git] 没有需要提交的变更")
        return False
    run_git("commit", "-m", message)
    print("[git] 已本地提交:", message)
    p = subprocess.run(["git", "-C", str(HUB), "push", "origin", "HEAD"], text=True, capture_output=True)
    if p.returncode:
        print("[git] 推送失败（提交已保留在本地）:", p.stderr.strip())
    else:
        print("[git] 已推送")
    return True


def toml_str(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def toml_inline(mapping: dict) -> str:
    if not mapping:
        return "{}"
    return "{ " + ", ".join(f"{json.dumps(str(k))} = {toml_str(v)}" for k, v in mapping.items()) + " }"


def sanitize(value: object, key_hint: str = "") -> object:
    if isinstance(value, dict):
        return {str(k): sanitize(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v, key_hint) for v in value]
    if value is None or isinstance(value, bool):
        return value
    if key_hint and SECRET_RE.search(key_hint):
        name = re.sub(r"[^A-Z0-9]+", "_", key_hint.upper()).strip("_") or "SECRET"
        return "${" + name + "}"
    return value


def normalize_server(name: str, raw: dict, source: str) -> dict:
    entry: dict = {"name": name, "source": source}
    for key in ("command", "args", "env", "headers", "timeoutSeconds", "description", "disabled", "cwd"):
        if key in raw:
            entry[key] = sanitize(raw[key])
    if "serverUrl" in raw:
        entry["serverUrl"] = sanitize(raw["serverUrl"])
    elif "url" in raw:
        entry["serverUrl"] = sanitize(raw["url"])
    if "bearer_token_env_var" in raw:
        entry["bearerTokenEnvVar"] = raw["bearer_token_env_var"]
    if "http_headers" in raw:
        entry["headers"] = sanitize(raw["http_headers"])
    return entry


def load_json(path: Path, default: object) -> object:
    try:
        text = path.read_text(encoding="utf-8").strip()
        return json.loads(text) if text else default
    except (OSError, json.JSONDecodeError):
        return default


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") or "server"


def link_dir(link: Path, target: Path) -> str:
    if link.is_symlink() or link.exists():
        if link.is_dir() and not any(link.iterdir()):
            link.rmdir()
        else:
            return f"已存在，跳过: {link}"
    try:
        os.symlink(target, link, target_is_directory=True)
        return f"软链: {link} -> {target}"
    except OSError:
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
            return f"junction: {link} -> {target}"
        raise


def link_file(link: Path, target: Path, stub: str) -> str:
    if link.is_symlink() or link.exists():
        return f"已存在，跳过: {link}"
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link)
        return f"软链: {link} -> {target}"
    except OSError:
        link.write_text(stub, encoding="utf-8")
        return f"指针桩: {link} -> {target}"


def init() -> None:
    print("[init] 仓库:", HUB)
    codex_rules = HOME / ".codex" / "AGENTS.md"
    ag_rules = HOME / ".gemini" / "AGENTS.md"
    rule = HUB / "AGENTS.md"
    print(link_file(codex_rules, rule, f"本文件由 agent-hub 管理。每次会话开始请先读取 {rule} 并遵守其中规则。\n"))
    print(link_file(ag_rules, rule, f"本文件由 agent-hub 管理。全局规则：@[agent-hub 全局规则]({rule.as_posix()})\n"))

    skill_dirs = [HOME / ".agents" / "skills", HOME / ".codex" / "skills", HOME / ".gemini" / "config" / "skills", HOME / ".workbuddy" / "skills", HOME / ".zcode" / "skills"]
    for src in SKILLS.iterdir():
        if not src.is_dir() or not (src / "SKILL.md").exists():
            continue
        for root in skill_dirs:
            root.mkdir(parents=True, exist_ok=True)
            print(link_dir(root / src.name, src))

    for mem in (HOME / ".workbuddy").glob("user-*-personal/MEMORY.md"):
        text = mem.read_text(encoding="utf-8") if mem.exists() else ""
        if "agent-hub-managed" in text:
            print("[init] 已存在受管指针:", mem)
            continue
        block = (
            f"\n\n{WB_MARKER}\n## 全局智能体规则同步\n"
            f"每次任务开始先读取 `{rule}` 与 `{HUB / 'INDEX.md'}`，并按其中的同步规则执行。"
            "对全局 agent 定义的任何修改必须先得到用户确认。\n"
            f"{WB_MARKER}\n"
        )
        mem.write_text(text.rstrip() + block, encoding="utf-8")
        print("[init] 已追加受管指针:", mem)

    render()
    update_index()
    print("[init] 完成。运行 python tools/sync.py status 查看详情。")


def collect_skills() -> list[str]:
    added: list[str] = []
    # 只收集用户自有技能：WorkBuddy skills 目录由应用市场管理，不复制入库（规则 3.1）
    roots = [HOME / ".agents" / "skills", HOME / ".codex" / "skills", HOME / ".gemini" / "config" / "skills", HOME / ".zcode" / "skills"]
    for root in roots:
        if not root.exists():
            continue
        for src in root.iterdir():
            if src.is_symlink() or not src.is_dir() or not (src / "SKILL.md").exists():
                continue
            dst = SKILLS / src.name
            if dst.exists():
                continue
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            added.append(src.name)
    return sorted(set(added))


def collect_mcp() -> tuple[list[str], int]:
    registry = load_json(REGISTRY, {"version": 1, "servers": []})
    inventory = load_json(INVENTORY, {"version": 1, "updated": "", "servers": []})
    existing = {s["name"] for s in registry.get("servers", [])}
    seen = {s["name"] for s in inventory.get("servers", [])}
    added: list[str] = []

    sources: list[tuple[str, dict]] = []
    wb = load_json(HOME / ".workbuddy" / "connectors" / "default" / "mcp.json", {})
    sources.append(("workbuddy", wb.get("mcpServers", {})))
    custom_wb = load_json(HOME / ".workbuddy" / "mcp.json", {})
    sources.append(("workbuddy-user", custom_wb.get("mcpServers", {})))
    ag = load_json(HOME / ".gemini" / "config" / "mcp_config.json", {})
    sources.append(("antigravity", ag.get("mcpServers", {})))
    try:
        with open(HOME / ".codex" / "config.toml", "rb") as fh:
            codex = tomllib.load(fh)
        sources.append(("codex", codex.get("mcp_servers", {})))
    except (OSError, tomllib.TOMLDecodeError):
        sources.append(("codex", {}))

    for source, servers in sources:
        for name, raw in servers.items():
            if name in SKIP_MCP or not isinstance(raw, dict):
                continue
            entry = normalize_server(name, raw, source)
            if name not in seen:
                inventory["servers"].append(entry)
                seen.add(name)
            is_disabled = bool(raw.get("disabled")) or raw.get("enabled") is False
            if not is_disabled and name not in existing:
                registry["servers"].append({**entry, "disabled": True})
                existing.add(name)
                added.append(name)

    inventory["updated"] = now()
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    INVENTORY.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sorted(set(added)), len(inventory["servers"])


def render() -> None:
    registry = load_json(REGISTRY, {"servers": []})
    wb_servers: dict = {}
    ag_servers: dict = {}
    toml_lines = [MANAGED_START]
    for s in registry.get("servers", []):
        name = s["name"]
        key = "agenthub_" + safe_name(name)
        disabled = bool(s.get("disabled", True))
        if s.get("serverUrl"):
            wb_entry: dict = {"type": "streamableHttp", "url": s["serverUrl"], "disabled": disabled}
            ag_entry: dict = {"serverUrl": s["serverUrl"], "disabled": disabled}
            if s.get("headers"):
                wb_entry["headers"] = s["headers"]
                ag_entry["headers"] = s["headers"]
            if s.get("timeoutSeconds"):
                wb_entry["timeout"] = s["timeoutSeconds"]
                ag_entry["timeoutSeconds"] = s["timeoutSeconds"]
            toml_lines += [f"[mcp_servers.{key}]", f"enabled = {'false' if disabled else 'true'}", f"url = {toml_str(s['serverUrl'])}"]
            if s.get("headers"):
                toml_lines.append("http_headers = " + toml_inline(s["headers"]))
            if s.get("bearerTokenEnvVar"):
                toml_lines.append("bearer_token_env_var = " + toml_str(s["bearerTokenEnvVar"]))
        elif s.get("command"):
            wb_entry = {"command": s["command"], "disabled": disabled}
            ag_entry = {"command": s["command"], "disabled": disabled}
            for k in ("args", "env", "cwd"):
                if k in s:
                    wb_entry[k] = s[k]
                    ag_entry[k] = s[k]
            if s.get("timeoutSeconds"):
                ag_entry["timeoutSeconds"] = s["timeoutSeconds"]
            toml_lines += [f"[mcp_servers.{key}]", f"enabled = {'false' if disabled else 'true'}", f"command = {toml_str(s['command'])}"]
            if s.get("args"):
                toml_lines.append("args = " + json.dumps(s["args"], ensure_ascii=False))
            if s.get("env"):
                toml_lines.append("env = " + toml_inline(s["env"]))
        else:
            continue
        if s.get("description"):
            wb_entry["description"] = s["description"]
            ag_entry["description"] = s["description"]
        wb_servers[name] = wb_entry
        ag_servers[name] = ag_entry
        if s.get("timeoutSeconds"):
            toml_lines.append("startup_timeout_sec = " + str(float(s["timeoutSeconds"])))
        toml_lines.append("")

    toml_lines.append(MANAGED_END)
    (HOME / ".workbuddy" / "mcp.json").write_text(
        json.dumps({"mcpServers": wb_servers}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    ag_path = HOME / ".gemini" / "config" / "mcp_config.json"
    ag_path.parent.mkdir(parents=True, exist_ok=True)
    ag_path.write_text(json.dumps({"mcpServers": ag_servers}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    codex_path = HOME / ".codex" / "config.toml"
    old = codex_path.read_text(encoding="utf-8") if codex_path.exists() else ""
    old = re.sub(re.escape(MANAGED_START) + r".*?" + re.escape(MANAGED_END) + r"\n?", "", old, flags=re.S)
    codex_path.write_text(old.rstrip() + "\n\n" + "\n".join(toml_lines) + "\n", encoding="utf-8")
    print(f"[render] 已生成 {len(wb_servers)} 个受管 MCP 配置（默认禁用）")


def strip_managed(text: str) -> str:
    return re.sub(re.escape(WB_MARKER) + r".*?" + re.escape(WB_MARKER), "", text, flags=re.S)


def personal_memory_files() -> list[Path]:
    return list((HOME / ".workbuddy").glob("user-*-personal/MEMORY.md")) if (HOME / ".workbuddy").exists() else []


def definition_pairs() -> list[tuple[Path, list[Path]]]:
    pairs = [
        (HUB / "AGENTS.md", [HOME / ".codex" / "AGENTS.md", HOME / ".gemini" / "AGENTS.md"]),
    ]
    for name in ("SOUL.md", "IDENTITY.md", "USER.md", "MEMORY.md"):
        pairs.append((HUB / "agents" / "workbuddy" / name, personal_memory_files() if name == "MEMORY.md" else [
            p.parent / name for p in personal_memory_files()
        ]))
    excluded = {e.get("target") for e in load_json(LOCAL_EXCLUSIONS, {}).get("exclude", []) if isinstance(e, dict)}
    return [(target, locals_) for target, locals_ in pairs if target.relative_to(HUB).as_posix() not in excluded]


def check_definitions() -> list[Path]:
    created: list[Path] = []
    PENDING.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
    for target, locals_ in definition_pairs():
        if not target.exists():
            continue
        expected = strip_managed(target.read_text(encoding="utf-8")).strip()
        for local in locals_:
            if not local.exists() or local.is_symlink():
                continue
            actual = strip_managed(local.read_text(encoding="utf-8")).strip()
            if not actual or actual == expected or "本文件由 agent-hub 管理" in actual:
                continue
            suffix = "" if not created else f"-{len(created) + 1}"
            path = PENDING / f"{stamp}-{target.stem}{suffix}.md"
            content = (
                f"TARGET: {target.relative_to(HUB).as_posix()}\n"
                f"SOURCE: {local}\n"
                f"REASON: 本地全局 agent 定义发生变化，需用户确认后同步入仓库\n\n---\n\n{actual}\n"
            )
            path.write_text(content, encoding="utf-8")
            created.append(path)
    return created


def approve(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    head, sep, body = text.partition("\n---\n")
    if not sep:
        raise RuntimeError("pending 文件格式错误：缺少 --- 分隔线")
    target_rel = ""
    for line in head.splitlines():
        if line.startswith("TARGET:"):
            target_rel = line.split(":", 1)[1].strip()
    if not target_rel:
        raise RuntimeError("pending 文件缺少 TARGET")
    target = HUB / target_rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body.lstrip("\n"), encoding="utf-8")
    update_index()
    commit_push(f"用户确认后同步全局 agent 定义: {target_rel}", [target_rel, "INDEX.md"])
    path.unlink()
    print("[approve] 已应用并归档:", target_rel)


def update_index() -> None:
    skills = sorted(p.name for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
    reg = load_json(REGISTRY, {"servers": []}).get("servers", [])
    inv = load_json(INVENTORY, {"servers": []}).get("servers", [])
    pending = sorted(p.name for p in PENDING.glob("*.md")) if PENDING.exists() else []
    lines = [
        "# agent-hub 当前清单",
        "",
        f"最后更新：{now()}",
        f"仓库：`{run_git('remote', 'get-url', 'origin', check=False) or 'git@github.com:litianjun737/Repository-of-agent-skills-MCP-.git'}`",
        "",
        "## Skills（用户自有，已软链到三端）",
        "",
    ]
    lines += [f"- `{name}`" for name in skills] or ["- 暂无"]
    lines += [
        "",
        "外部技能（由软件管理、未复制入库）：`ego-browser`（软链到 `~/.local/share/ego/ego-skills`）；WorkBuddy 市场技能约 268 项。",
        "",
        "## MCP",
        "",
        f"- 受管清单 `mcp/registry.json`：{len(reg)} 项（默认禁用，渲染到 `~/.workbuddy/mcp.json`、`~/.gemini/config/mcp_config.json`、`~/.codex/config.toml` 的受管块）。",
        f"- 盘点 `mcp/inventory.json`：{len(inv)} 项，敏感字段已替换为 `${{ENV_VAR}}`，只读不代表启用。",
        "",
        "## 全局 agent 定义",
        "",
        "- `AGENTS.md`（本仓库规则）",
        "- `agents/workbuddy/{SOUL.md,IDENTITY.md,USER.md,MEMORY.md}`",
        "- `agents/codex/`、`agents/antigravity/` 为说明文件；实际全局入口由 `init` 指向 `AGENTS.md`。",
        "",
        "## 待确认事项",
        "",
    ]
    lines += [f"- `{name}`" for name in pending] or ["- 无"]
    INDEX.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="agent-hub sync")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("collect")
    sub.add_parser("daily")
    sub.add_parser("render")
    sub.add_parser("check")
    sub.add_parser("status")
    ap = sub.add_parser("approve")
    ap.add_argument("pending_file")
    args = parser.parse_args()

    if args.cmd == "init":
        init()
    elif args.cmd == "collect":
        added_skills = collect_skills()
        added_mcp, inv_count = collect_mcp()
        update_index()
        print("[collect] 新技能:", added_skills or "无")
        print("[collect] 新 MCP:", added_mcp or "无", "| 盘点总数:", inv_count)
        created = check_definitions()
        if created:
            print("[collect] 检测到全局 agent 定义变更，已暂停提交，等待用户确认:")
            for p in created:
                print("  -", p)
            sys.exit(2)
        commit_push("chore: 同步新增 skill / MCP", ["skills", "mcp", "tools", "INDEX.md"])
    elif args.cmd == "daily":
        added_skills = collect_skills()
        added_mcp, inv_count = collect_mcp()
        update_index()
        print("[daily] 新技能:", added_skills or "无")
        print("[daily] 新 MCP:", added_mcp or "无", "| 盘点总数:", inv_count)
        commit_push("chore: 每日同步新增 skill / MCP", ["skills", "mcp", "tools", "INDEX.md"])
    elif args.cmd == "render":
        render()
        update_index()
    elif args.cmd == "check":
        created = check_definitions()
        if created:
            print("[check] 需要用户确认的全局 agent 定义变更:")
            for p in created:
                print("  -", p)
            sys.exit(2)
        print("[check] 未发现全局 agent 定义漂移")
    elif args.cmd == "approve":
        approve(Path(args.pending_file).resolve())
    elif args.cmd == "status":
        reg = load_json(REGISTRY, {"servers": []}).get("servers", [])
        inv = load_json(INVENTORY, {"servers": []}).get("servers", [])
        skills = [p.name for p in SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").exists()]
        print("仓库:", HUB)
        print("技能:", len(skills), skills)
        print("受管 MCP:", len(reg), "| 盘点 MCP:", len(inv))
        print("待确认:", [p.name for p in PENDING.glob("*.md")] if PENDING.exists() else [])


if __name__ == "__main__":
    main()
