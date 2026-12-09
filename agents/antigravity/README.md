# Antigravity 全局 agent 定义

Antigravity 的全局规则入口是 `~/.gemini/AGENTS.md`，已由 `tools/sync.py init` 指向本仓库根目录的 `AGENTS.md`。

它另有模块化全局规则目录 `~/.gemini/config/rules/*.md`，每个文件需要 YAML `trigger`（`always_on`、`model_decision`、`glob`、`manual`）。当前本机未创建模块化规则。

自定义 agent 通常随插件以 `agents/<名字>.md` 分发；不要绕过 `AGENTS.md` 第 4 节的确认流程直接变更全局定义。
