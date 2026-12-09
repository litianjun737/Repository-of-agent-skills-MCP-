#!/usr/bin/env python3
"""生成本周整理报告；涉及全局 agent 定义变更时只标记，不自动应用。"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HUB / "tools"))
import sync  # noqa: E402


def main() -> None:
    today = dt.date.today()
    monday = today - dt.timedelta(days=today.weekday())
    year, week, _ = today.isocalendar()
    report = HUB / "reports" / f"{year}-W{week:02d}.md"
    report.parent.mkdir(parents=True, exist_ok=True)

    log = sync.run_git("log", f"--since={monday.isoformat()} 00:00:00", "--pretty=format:- %h %ad %s", "--date=short", check=False)
    changed = sync.run_git("status", "--porcelain", check=False)
    skills = sorted(p.name for p in sync.SKILLS.iterdir() if p.is_dir() and (p / "SKILL.md").exists())
    reg = sync.load_json(sync.REGISTRY, {"servers": []}).get("servers", [])
    inv = sync.load_json(sync.INVENTORY, {"servers": []}).get("servers", [])
    pending = sync.check_definitions()

    lines = [
        f"# 本周整理报告 {year}-W{week:02d}",
        "",
        f"统计区间：{monday.isoformat()} 至 {today.isoformat()}",
        "",
        "## 本周仓库提交",
        "",
        log or "- 无提交",
        "",
        "## 当前清单",
        "",
        f"- Skills（{len(skills)}）：" + "、".join(f"`{n}`" for n in skills),
        f"- 受管 MCP（{len(reg)}），盘点 MCP（{len(inv)}）。",
        "",
        "## 全局 agent 定义检查",
        "",
    ]
    if pending:
        lines.append("**需要用户确认**：检测到以下全局 agent 定义变更，未自动同步、未自动应用：")
        lines.append("")
        lines += [f"- `{p.name}`" for p in pending]
        lines += ["", "请用户逐项确认后运行 `python tools/sync.py approve <pending文件>`。"]
    else:
        lines.append("未发现全局 agent 定义漂移，可以提交本报告与 INDEX.md。")

    lines += ["", "## 工作区未提交变更", "", "```", changed or "(none)", "```", ""]
    report.write_text("\n".join(lines), encoding="utf-8")
    print("[weekly] 已生成:", report)
    if pending:
        print("[weekly] 需要用户确认的全局 agent 定义变更:", len(pending))
        sys.exit(2)


if __name__ == "__main__":
    main()
