# Codex 全局 agent 定义

Codex 的全局规则入口是 `~/.codex/AGENTS.md`，已由 `tools/sync.py init` 指向本仓库根目录的 `AGENTS.md`。

自定义子智能体定义为 `~/.codex/agents/<名字>.toml`，必填字段是 `name`、`description`、`developer_instructions`。当前本机未创建自定义子智能体。

如需新增或变更 Codex 的全局 agent 定义，按 `AGENTS.md` 第 4 节走确认流程，不要直接修改本地文件后提交。
