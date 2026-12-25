# agent-hub 当前清单

最后更新：2026-12-25T22:00:25+08:00
仓库：`https://github.com/litianjun737/Repository-of-agent-skills-MCP-.git`

## Skills（用户自有，已软链到三端）

- `agent-reach`
- `apple-design`
- `architect`
- `arena`
- `benchmark-checklist`
- `blast-radius`
- `bro`
- `cli-anything`
- `cli-hub-meta-skill`
- `codebase-design`
- `correct`
- `create-verification-skill`
- `diagnosing-bugs`
- `directing-stickman-videos`
- `domain-modeling`
- `ego-browser`
- `ev-charger-weekly-report`
- `grilling`
- `handoff`
- `horizon`
- `how`
- `ima-skill`
- `ima-skills`
- `improve-codebase-architecture`
- `in-your-own-words`
- `interrogate`
- `maintain-verification-skill`
- `matt-tdd`
- `matt-teach`
- `no-comments`
- `no-prose`
- `paseo`
- `paseo-advisor`
- `paseo-committee`
- `paseo-handoff`
- `paseo-help`
- `paseo-plugin`
- `pdf-pro-translator`
- `poteto-mode`
- `principle-attack-the-premise`
- `principle-boundary-discipline`
- `principle-build-the-lever`
- `principle-encode-lessons-in-structure`
- `principle-exhaust-the-design-space`
- `principle-experience-first`
- `principle-explain-the-number`
- `principle-fix-root-causes`
- `principle-foundational-thinking`
- `principle-guard-the-context-window`
- `principle-laziness-protocol`
- `principle-make-operations-idempotent`
- `principle-migrate-callers-then-delete-legacy-apis`
- `principle-minimize-reader-load`
- `principle-model-the-domain`
- `principle-never-block-on-the-human`
- `principle-outcome-oriented-execution`
- `principle-prove-it-works`
- `principle-redesign-from-first-principles`
- `principle-separate-before-serializing-shared-state`
- `principle-sequence-verifiable-units`
- `principle-subtract-before-you-add`
- `principle-test-behavior-not-implementation`
- `principle-type-system-discipline`
- `reframe`
- `retro`
- `reverse-engineer-anything`
- `setup-matt-pocock-skills`
- `sharpen`
- `show-me-your-work`
- `swarm`
- `tdd`
- `teach`
- `technical-writing`
- `to-spec`
- `to-tickets`
- `triage`
- `unslop`
- `wechat-history-reader`
- `why`
- `writing-for-agents`

外部技能（由软件管理、未复制入库）：`ego-browser`（软链到 `~/.local/share/ego/ego-skills`）；WorkBuddy 市场技能约 268 项。

## MCP

- 受管清单 `mcp/registry.json`：4 项（默认禁用，渲染到 `~/.workbuddy/mcp.json`、`~/.gemini/config/mcp_config.json`、`~/.codex/config.toml` 的受管块）。
- 盘点 `mcp/inventory.json`：278 项，敏感字段已替换为 `${ENV_VAR}`，只读不代表启用。

## 全局 agent 定义

- `AGENTS.md`（本仓库规则）
- `agents/workbuddy/{SOUL.md,IDENTITY.md,USER.md,MEMORY.md}`
- `agents/codex/`、`agents/antigravity/` 为说明文件；实际全局入口由 `init` 指向 `AGENTS.md`。

## 待确认事项

- 无
