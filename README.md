# feishu-codex-claude-bridge

这是一个面向个人远程研发的飞书桥接项目：在飞书里发消息，本机调用 Claude Code 或 Codex，读取/修改本机项目，并把结果回到飞书卡片。

当前状态：`0.1.0-alpha`。它优先服务个人/小团队的远程编程工作流，不是一个通用客服机器人框架。

## 为什么不是又一个通用 AI Bot

这个项目的定位是：**Feishu-first remote development bridge for local Codex CLI and Claude Code workflows**。

它和普通 IM bot 的区别：

- 先假设你在本机已经有 Codex CLI 和 Claude Code，而不是在云端托管一个通用机器人。
- 默认工作入口是飞书，适合中文办公和移动端远程控制。
- 支持 Claude Code 和 `/codex` 两条本机 agent 路由。
- 有共享记忆、项目索引、任务日志、`/cancel`、`/diff`、保守 `/rollback`。
- 有 `BRIDGE_ALLOWED_DIRS`，尽量把远程编辑限制在明确目录里。
- 针对飞书卡片和中文表格做了本地适配。

推荐安装顺序是：

1. 先安装并登录 Codex CLI。
2. 再安装 Claude Code。
3. 用 Codex 辅助配置 Claude Code，使 Claude Code 通过 DeepSeek Anthropic-compatible API 工作，避免打开交互式登录界面。
4. 最后配置并启动本项目的 Feishu bridge。

## 1. 前置条件

- Windows 10/11
- PowerShell
- Git
- Node.js 18+
- Python 3.10+
- 一个飞书自建应用，启用 Bot 和长连接事件 `im.message.receive_v1`
- DeepSeek API Key
- Codex CLI 可用

## 2. 先安装 Codex CLI

```powershell
npm install -g @openai/codex@latest
codex --version
```

首次使用时先完成 Codex 登录/授权：

```powershell
codex
```

验证 Codex 能正常响应：

```powershell
"Reply exactly OK" | codex -a never exec --sandbox workspace-write --skip-git-repo-check --color never -
```

如果这一步不可用，先不要继续配置 bridge。这个项目的 `/codex` 路由依赖本机 Codex CLI。

## 3. 安装 Claude Code

```powershell
npm install -g @anthropic-ai/claude-code
claude --version
```

Claude Code 默认会引导登录 Anthropic。这个项目的推荐方式不是走登录界面，而是把 Claude Code 配到 DeepSeek 的 Anthropic-compatible API。

## 4. 用 Codex 辅助配置 Claude Code 到 DeepSeek V4 Pro

DeepSeek 官方 Claude Code 集成使用这些环境变量：

```powershell
$env:ANTHROPIC_BASE_URL="https://api.deepseek.com/anthropic"
$env:ANTHROPIC_AUTH_TOKEN="<your DeepSeek API Key>"
$env:ANTHROPIC_MODEL="deepseek-v4-pro[1m]"
$env:ANTHROPIC_DEFAULT_OPUS_MODEL="deepseek-v4-pro[1m]"
$env:ANTHROPIC_DEFAULT_SONNET_MODEL="deepseek-v4-pro[1m]"
$env:ANTHROPIC_DEFAULT_HAIKU_MODEL="deepseek-v4-flash"
$env:CLAUDE_CODE_SUBAGENT_MODEL="deepseek-v4-flash"
$env:CLAUDE_CODE_EFFORT_LEVEL="max"
$env:DISABLE_LOGIN_COMMAND="1"
```

要永久写入当前 Windows 用户环境变量，可执行：

```powershell
[Environment]::SetEnvironmentVariable("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_AUTH_TOKEN", "<your DeepSeek API Key>", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_DEFAULT_OPUS_MODEL", "deepseek-v4-pro[1m]", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_DEFAULT_SONNET_MODEL", "deepseek-v4-pro[1m]", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_DEFAULT_HAIKU_MODEL", "deepseek-v4-flash", "User")
[Environment]::SetEnvironmentVariable("CLAUDE_CODE_SUBAGENT_MODEL", "deepseek-v4-flash", "User")
[Environment]::SetEnvironmentVariable("CLAUDE_CODE_EFFORT_LEVEL", "max", "User")
[Environment]::SetEnvironmentVariable("DISABLE_LOGIN_COMMAND", "1", "User")
```

写入后重开一个 PowerShell，再验证：

```powershell
"你好，回复 OK" | claude -p --input-format text
```

如果能直接返回，不出现浏览器登录或交互式登录界面，说明 Claude Code 已可用于 bridge。

可以让 Codex 帮你检查配置：

```powershell
codex -a never exec --sandbox workspace-write --skip-git-repo-check --color never "检查这台电脑的 claude/codex 命令是否可用，不要打印任何 API key 或 secret"
```

## 5. 配置 Feishu Bridge

安装 Python 依赖：

```powershell
cd D:\feishu-codex-claude-bridge
pip install -r requirements.txt
```

复制配置模板：

```powershell
Copy-Item .env.example .env
```

编辑 `.env`，至少配置：

```dotenv
FEISHU_APP_ID=cli_xxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxx
CLAUDE_PROJECT_DIR=D:\your\project\path

CODEX_PROVIDER=cli
CODEX_TIMEOUT=600
```

建议保留这些默认项：

```dotenv
BRIDGE_TASK_START_NOTICE=auto
BRIDGE_TASK_START_NOTICE_DELAY=60
BRIDGE_ALLOWED_DIRS=D:\your\project\path;D:\feishu-codex-claude-bridge
BRIDGE_REPORT_DIR=.bridge-reports
BRIDGE_TASK_LOG_DIR=.bridge-reports\tasks
BRIDGE_SNAPSHOT_DIR=.bridge-reports\snapshots
BRIDGE_INDEX_FILE=.bridge-reports\project_index.json
```

不要把 `.env` 提交到 git。

## 6. 启动

```powershell
python .\feishu_bridge.py
```

看到类似输出即表示已连接：

```text
Feishu Bridge starting (WebSocket mode)
Waiting for Feishu messages...
connected to wss://msg-frontier.feishu.cn/...
```

后台启动示例：

```powershell
Start-Process -FilePath "python" `
  -ArgumentList @("-u", "D:\feishu-codex-claude-bridge\feishu_bridge.py") `
  -WorkingDirectory "D:\feishu-codex-claude-bridge" `
  -WindowStyle Hidden `
  -RedirectStandardOutput "D:\feishu-codex-claude-bridge\.bridge-reports\bridge.stdout.log" `
  -RedirectStandardError "D:\feishu-codex-claude-bridge\.bridge-reports\bridge.stderr.log"
```

## 7. 飞书里可用的命令

常用：

```text
/health
/index
/project
/find <关键词>
/recent
/tasks
/task
/logs
/diff
/rollback
/cancel
```

Codex：

```text
/codex <任务>
/codex-status
```

记忆：

```text
/remember <需要长期记住的事实或偏好>
/memory
/forget <id|文本>
/clear
```

说明：

- `/cancel` 默认取消最近运行中的任务。
- `/logs` 默认查看最近任务日志。
- `/diff` 默认查看最近任务 diff。
- `/rollback` 默认回滚最近已完成任务；如果任务结束后你又手动改过文件，bridge 会拒绝回滚，避免覆盖新改动。
- 任务运行超过 `BRIDGE_TASK_START_NOTICE_DELAY` 秒才会发提醒，默认 60 秒。

## 8. 当前项目能力

- 飞书 WebSocket 长连接，无需公网 URL。
- Claude Code 默认走 DeepSeek V4 Pro。
- `/codex` 直接调用本机 Codex CLI。
- Claude Code 和 Codex 共享 bridge 记忆。
- 飞书卡片支持 JSON 2.0，并尽量把 Markdown 表格转为原生表格。
- 单实例锁，避免多个 bridge 抢消息。
- 任务状态、日志、取消。
- 任务前后 git 快照、`/diff`、保守 `/rollback`。
- 项目索引、`/project`、`/find`、`/recent`。
- allowlist 限制远程任务可操作目录。

## 9. 故障排查

### Claude Code 仍然要求登录

检查新 PowerShell 里是否能看到环境变量：

```powershell
$env:ANTHROPIC_BASE_URL
$env:ANTHROPIC_MODEL
```

不要在聊天、日志或截图里暴露 `$env:ANTHROPIC_AUTH_TOKEN`。

### 飞书里输出乱码

bridge 已使用 stdin 调用 Claude Code：

```powershell
"你好" | claude -p --input-format text
```

如果这条本地命令正常，但飞书仍乱码，重启 bridge。

### Codex 失败

检查：

```powershell
codex --version
/codex-status
```

如果 Codex CLI 显示 usage limit，这不是 bridge 错误，等待额度恢复或切换 API 配置。

### 回滚失败

`/rollback` 是保守模式。如果任务结束后工作区又变了，它会拒绝回滚。先用：

```text
/diff
/logs
```

确认变化后再手动处理。

## 10. 发布到 GitHub 前

先看：

```text
docs/PUBLICATION_CHECKLIST.md
SECURITY.md
```

推荐首次提交只包含源码、说明、示例配置和技能文件：

```powershell
git add feishu_bridge.py feishu_codex_claude_bridge .claude .env.example .gitignore CLAUDE.md README.md SECURITY.md LICENSE requirements.txt docs
git commit -m "Initial alpha release"
```

确认这些文件没有进入 git：

```powershell
git status --ignored --short
```

`.env`、`.conversation_memory.json`、`.bridge-memory/`、`.bridge-reports/`、`.search-cache/`、本地备份文件都必须保持 ignored。

## 11. 参考

- Claude Code settings: https://docs.anthropic.com/en/docs/claude-code/settings
- Claude Code environment variables: https://code.claude.com/docs/en/env-vars
- DeepSeek Claude Code integration: https://api-docs.deepseek.com/guides/agent_integrations/claude_code
- DeepSeek Anthropic API compatibility: https://api-docs.deepseek.com/guides/anthropic_api
