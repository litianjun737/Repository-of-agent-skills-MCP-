# agent-hub

跨 WorkBuddy / Codex / Antigravity 的智能体单一真源。规则见 `AGENTS.md`，当前清单见 `INDEX.md`。

## 新电脑接入

```bash
git clone git@github.com:litianjun737/Repository-of-agent-skills-MCP-.git ~/agent-hub
cd ~/agent-hub
python tools/sync.py init
```

`init` 做四件事：

1. 把 `skills/` 下每个技能软链到 Codex、Antigravity、WorkBuddy 的技能目录（Windows 下若文件软链受限，会写指针桩文件，技能内容仍以本仓库为准）。
2. 让 Codex 与 Antigravity 的全局规则入口指向本仓库的 `AGENTS.md`。
3. 在 WorkBuddy 个人 `MEMORY.md` 追加一段受管指针，要求每次任务先读本仓库规则。
4. 依据 `mcp/registry.json` 渲染三端原生 MCP 配置；Codex 配置只写入带标记的管理块，不覆盖原有内容。

## 日常命令

```bash
python tools/sync.py status                      # 查看清单与待确认事项
python tools/sync.py collect                     # 收集新 skill / MCP 并更新 INDEX
python tools/sync.py render                      # 从 registry 重新生成三端 MCP 配置
python tools/sync.py check                       # 检查全局 agent 定义是否被改动
python tools/sync.py approve pending/xxx.md      # 用户确认后应用某个定义变更
python tools/weekly.py                           # 生成本周整理报告
```

## 严禁入库

`auth.json`、`settings.json`、各类 sqlite / db、会话记录、连接器运行状态、任何令牌与密码。MCP 配置只保留 `${ENV_VAR}` 占位符。
