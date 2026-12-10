# agent-hub 当前清单

最后更新：2026-12-10T21:51:43+08:00
仓库：`https://github.com/litianjun737/Repository-of-agent-skills-MCP-.git`

## Skills（用户自有，已软链到三端）

- `apple-design`
- `cli-anything`
- `cli-hub-meta-skill`
- `directing-stickman-videos`
- `ego-browser`
- `ev-charger-weekly-report`
- `ima-skills`
- `pdf-pro-translator`
- `wechat-history-reader`

外部技能（由软件管理、未复制入库）：`ego-browser`（软链到 `~/.local/share/ego/ego-skills`）；WorkBuddy 市场技能约 268 项。

## MCP

- 受管清单 `mcp/registry.json`：1 项（默认禁用，渲染到 `~/.workbuddy/mcp.json`、`~/.gemini/config/mcp_config.json`、`~/.codex/config.toml` 的受管块）。
- 盘点 `mcp/inventory.json`：239 项，敏感字段已替换为 `${ENV_VAR}`，只读不代表启用。

## 全局 agent 定义

- `AGENTS.md`（本仓库规则）
- `agents/workbuddy/{SOUL.md,IDENTITY.md,USER.md,MEMORY.md}`
- `agents/codex/`、`agents/antigravity/` 为说明文件；实际全局入口由 `init` 指向 `AGENTS.md`。

## 待确认事项

- 无
