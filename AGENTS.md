# 全局智能体规则（agent-hub 单一真源）

本文件是 WorkBuddy、Codex、Antigravity 及其他智能体共用的跨软件全局规则。仓库：`git@github.com:litianjun737/Repository-of-agent-skills-MCP-.git`。任何软件在本机启动会话时，必须**先读取本文件与 `INDEX.md`**，再开展工作；不要假设自己已经知道有哪些技能、MCP 和全局约束。

## 1. 启动时必做

1. 读取 `AGENTS.md`（本文件）和 `INDEX.md`。
2. 读取 `mcp/registry.json`，了解当前受管的 MCP 清单；`mcp/inventory.json` 是只读盘点，不代表已启用。
3. 浏览 `skills/` 下每个 `SKILL.md` 的 `name` 与 `description`，这就是可用技能索引。
4. 按第 6 节找到自己在本机的入口，确认规则、技能和 MCP 的本地映射已就位；若未就位，运行 `python tools/sync.py init`。

## 2. 硬规则（不可被项目规则覆盖）

- 不得把令牌、密码、API key、Cookie 或任何凭据写入本仓库；一律使用 `${ENV_VAR}` 占位符，真实值留在各软件本地授权存储里。
- 不得自动修改“全局 agent 定义”（见第 4 节）。这是需要用户逐次确认的唯一类别。
- 新增 skill 或 MCP 必须同步进本仓库（第 3 节），不能只留在某个软件的私有目录。
- 每周整理必须生成报告（第 5 节），并显式说明是否涉及全局 agent 定义。

项目内的 `AGENTS.md` / `CLAUDE.md` / `.agents/rules/` 可以补充细节，但不得与本文件的硬规则冲突。

## 3. 自动同步（允许，无需逐次确认）

### 3.1 新增 skill

当任一软件新建、安装或获取到新 skill 时：

1. 复制完整技能目录到 `skills/<技能名>/`，保留 `SKILL.md`；frontmatter 至少包含 `name` 和 `description`，其他软件特有的字段放在后面。
2. 只同步用户自有技能。软件应用市场自带、版本由软件管理的技能不要复制，只在 `INDEX.md` 注明来源。
3. 更新 `INDEX.md` 的技能清单，然后运行 `python tools/sync.py collect` 并提交推送。
4. 本机其他软件的技能目录由 `init` 建立的软链自动获得该技能。

### 3.2 新增 MCP

当任一软件新增 MCP server 时：

1. 在 `mcp/registry.json` 增加一条**中性格式**记录，默认 `"disabled": true`，字段只用：`name`、`command`、`args`、`env`、`serverUrl`、`headers`、`timeoutSeconds`、`description`、`disabled`。
2. 敏感值写成 `${ENV_VAR}`；例如 `"Authorization": "Bearer ${MY_MCP_TOKEN}"`。
3. 运行 `python tools/sync.py render` 生成本地原生配置：WorkBuddy 写 `~/.workbuddy/mcp.json`，Antigravity 写 `~/.gemini/config/mcp_config.json`，Codex 在 `~/.codex/config.toml` 的 `agent-hub managed` 标记块内写入 `[mcp_servers.agenthub_*]`（不会覆盖用户原有配置）。
4. 更新 `INDEX.md` 并提交推送。

注意：MCP 只是“入库/生成配置”，默认禁用；是否启用仍由用户在各软件中决定。

## 4. 必须确认的变更（禁止自动提交）

以下文件视为**全局 agent 定义**：

- 本仓库的 `AGENTS.md`、`agents/**`（含 `agents/workbuddy/SOUL.md`、`IDENTITY.md`、`USER.md`、`MEMORY.md`）。
- 各软件本地全局规则文件：`~/.codex/AGENTS.md`、`~/.gemini/AGENTS.md`、WorkBuddy 个人目录的 `MEMORY.md`。

任何智能体如需修改上述文件，**不得直接修改、不得直接提交、不得推送**。必须：

1. 在 `pending/` 下新建 `YYYYMMDD-HHMM-主题.md`，写清目标路径、变更原因、完整新内容（纯 Markdown，不要用代码块包裹整篇内容）。
2. 停止操作，明确告诉用户：“检测到全局 agent 定义变更，需要你确认后才可应用。”
3. 只有用户明确同意后，才运行 `python tools/sync.py approve <pending文件>` 应用并推送。用户拒绝时删除该 pending 文件。

`pending/` 已加入 `.gitignore`，提案文件不会被自动上传。

## 5. 每周整理

每周运行 `python tools/weekly.py`，它会：

- 汇总本周新增/更新的 skill、MCP 与配置变更；
- 检查第 4 节文件是否发生漂移；
- 生成 `reports/YYYY-Www.md`。

如果报告里出现全局 agent 定义变更，**必须按第 4 节流程先让用户确认，不得自动提交该部分**；其余内容可以提交推送。没有待确认事项时，可提交报告和 `INDEX.md`。

## 6. 本机路径映射（Windows 示例，其他系统把 `~` 换成用户主目录）

| 软件 | 全局规则入口 | 技能目录 | MCP 配置 |
|---|---|---|---|
| Codex | `~/.codex/AGENTS.md` | `~/.agents/skills/<技能名>` | `~/.codex/config.toml` 中 `[mcp_servers.agenthub_*]` |
| Antigravity | `~/.gemini/AGENTS.md` | `~/.gemini/config/skills/<技能名>` | `~/.gemini/config/mcp_config.json` |
| WorkBuddy | `~/.workbuddy/user-*-personal/MEMORY.md` 中的受管指针块 | `~/.workbuddy/skills/<技能名>` | `~/.workbuddy/mcp.json` |

仓库在本机的默认位置：`~/agent-hub`。新电脑接入方式：

```bash
git clone git@github.com:litianjun737/Repository-of-agent-skills-MCP-.git ~/agent-hub
cd ~/agent-hub
python tools/sync.py init
```

`init` 会建立软链（失败时写指针桩文件）、渲染 MCP 配置，并把 WorkBuddy 的 `MEMORY.md` 指向本文件；它不会覆盖用户已有的非受管内容。
