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
- 飞书应用权限需要覆盖消息收发和消息资源读取，用于下载用户发来的文件附件
- 如需飞书文档功能（长回复自动转在线文档、`/doc` 命令、读取飞书文档内容），还需开通 `docx:document` 和 `docx:document:readonly` 权限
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
CLAUDE_TIMEOUT=1800
CODEX_TIMEOUT=1800
```

公开默认配置不会绕过 Claude Code 的权限确认。`CLAUDE_ADD_ALLOWED_DIRS=1` 会把 `BRIDGE_ALLOWED_DIRS` 里的目录同步传给 Claude Code 的 `--add-dir`，适合大多数本机开发场景：

```dotenv
CLAUDE_ADD_ALLOWED_DIRS=1
```

如果你是在自己的可信电脑上做远程无人值守开发，不希望每次点“允许”，可以显式开启：

```dotenv
CLAUDE_PERMISSION_MODE=bypassPermissions
CLAUDE_ADD_ALLOWED_DIRS=1
```

`bypassPermissions` 会跳过 Claude Code 自身的交互式权限弹窗，所以务必把 `BRIDGE_ALLOWED_DIRS` 控制在最小范围，不要给整盘或用户根目录。

建议保留这些默认项：

```dotenv
BRIDGE_TASK_START_NOTICE=auto
BRIDGE_TASK_START_NOTICE_DELAY=60
BRIDGE_RESTART_ENABLED=1
BRIDGE_RESTART_DELAY=3
BRIDGE_RESTART_RELOAD_WINDOWS_ENV=1
BRIDGE_ALLOWED_DIRS=D:\your\project\path;D:\feishu-codex-claude-bridge
BRIDGE_REPORT_DIR=.bridge-reports
BRIDGE_TASK_LOG_DIR=.bridge-reports\tasks
BRIDGE_SNAPSHOT_DIR=.bridge-reports\snapshots
BRIDGE_INDEX_FILE=.bridge-reports\project_index.json
BRIDGE_ATTACHMENT_ENABLED=1
BRIDGE_ATTACHMENT_DIR=.bridge-reports\attachments
BRIDGE_ATTACHMENT_MAX_BYTES=26214400
BRIDGE_ATTACHMENT_TEXT_MAX_CHARS=20000
```

不要把 `.env` 提交到 git。

如果要让 bridge 分析飞书里直接发送的文件，需要在飞书开放平台给应用开通消息读取/发送相关权限。附件下载使用飞书接口 [`GET /open-apis/im/v1/messages/:message_id/resources/:file_key`](https://open.feishu.cn/document/server-docs/im-v1/message/get-2)，官方文档称它用于获取消息中的资源文件，包括音频、视频、图片和文件。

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

如果 bridge 已经在跑，推荐直接在飞书里发送：

```text
/restart
```

如果 bridge 已经挂了，飞书命令收不到，可以在本机运行兜底脚本：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restart_bridge.ps1
```

Windows 上也可以直接双击项目根目录的 `restart_bridge.bat`。

Git Bash 里可以运行：

```bash
bash scripts/restart_bridge.sh
```

## 7. 飞书里可用的命令

常用：

直接发送 TXT/MD/CSV/JSON/PDF/DOCX/XLSX/PPTX 文件，可以让 bridge 下载并抽取文本后交给 agent 分析。

直接发送飞书文档链接（如 `https://bytedance.feishu.cn/docx/xxx`），bridge 会自动获取文档全文并注入对话上下文。

```text
/health
/timeout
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
/restart
/doc [标题]
/txt
```

文档：

- `/doc` 把最近一次 Claude/Codex 回复发布成飞书在线文档，方便分享和归档。
- `/doc <标题>` 同上，但自定义文档标题。
- `/txt` 把最近一次回复以纯文本形式输出（非飞书卡片），自动去除表格，方便直接复制粘贴。

当 Claude/Codex 回复超过约 15000 字符时，bridge 会自动创建飞书文档并发送文档链接，避免卡片截断。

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
- `/timeout` 查看 Claude/Codex 当前超时设置。
- 任务运行超过 `BRIDGE_TASK_START_NOTICE_DELAY` 秒才会发提醒，默认 60 秒。
- `/restart` 会重启 bridge 进程，并重新读取 `.env` 和 Windows 用户/系统环境变量。你也可以直接发送“重启 bridge 进程”。
- Claude Code 默认会同步 `BRIDGE_ALLOWED_DIRS` 到 `--add-dir`；可信私人机器可通过 `CLAUDE_PERMISSION_MODE=bypassPermissions` 开启无人值守模式。

## 8. 当前项目能力

- 飞书 WebSocket 长连接，无需公网 URL。
- Claude Code 默认走 DeepSeek V4 Pro。
- `/codex` 直接调用本机 Codex CLI。
- Claude Code 和 Codex 共享 bridge 记忆。
- 飞书卡片支持 JSON 2.0，并尽量把 Markdown 表格转为原生表格。
- 飞书文档支持：长回复自动转在线文档、`/doc` 命令发布文档、识别飞书文档链接并获取全文。
- `/txt` 纯文本输出（去除表格），方便复制粘贴。
- 飞书文件附件下载和文本抽取：TXT/MD/CSV/JSON/PDF/DOCX/XLSX/PPTX。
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

### 飞书文件无法读取

先发 `/health`，确认 `Attachment reading: enabled`。如果回复里出现下载失败，通常是飞书应用权限未开通消息资源读取，或文件超过 `BRIDGE_ATTACHMENT_MAX_BYTES`。修改 `.env` 后需要重启 bridge。

PDF 文本抽取依赖 `pypdf`，执行 `pip install -r requirements.txt` 后再重启。图片会被下载并把本地路径放入 prompt；当前 bridge 只做文本抽取，不内置 OCR。

### 改完配置不知道在哪里重启

bridge 正常在线时，在飞书里发 `/restart`。它会短暂离线几秒，然后重新加载 `.env` 和 Windows 用户/系统环境变量。重启后发 `/health` 看新的 pid 和配置。

如果 bridge 已经离线，在项目目录本机运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restart_bridge.ps1
```

或者直接双击项目根目录的 `restart_bridge.bat`。

如果你用 Git Bash：

```bash
bash scripts/restart_bridge.sh
```

### Claude Code 要求本机点击允许

公开默认配置保留 Claude Code 自身的权限确认。如果你是在自己的可信电脑上远程使用，先发 `/health`，确认：

```text
Claude add allowed dirs: yes
```

然后在 `.env` 里显式开启无人值守模式：

```dotenv
CLAUDE_PERMISSION_MODE=bypassPermissions
CLAUDE_ADD_ALLOWED_DIRS=1
```

发送 `/restart` 后，bridge 调用 Claude Code 时会加上 `--permission-mode bypassPermissions --add-dir <BRIDGE_ALLOWED_DIRS>`，不用在电脑前点“允许”。安全前提是 `BRIDGE_ALLOWED_DIRS` 不要给到整盘、用户根目录或包含大量私密文件的目录。

### Claude Code timed out

默认 `CLAUDE_TIMEOUT=1800`，适合较长的代码修改或报告分析。若任务仍超时，在 `.env` 里提高：

```dotenv
CLAUDE_TIMEOUT=3600
CODEX_TIMEOUT=3600
```

然后发送 `/restart`。运行中可以用 `/cancel` 停止；结束后可用 `/logs` 看任务日志。飞书里发 `/timeout` 可以查看当前生效值。

### Codex 失败

检查：

```powershell
codex --version
/codex-status
```

如果 Codex CLI 显示 usage limit，这不是 bridge 错误，等待额度恢复或切换 API 配置。

### 飞书文档功能不可用

`/doc` 或长文本自动转文档失败，通常是飞书应用未开通文档权限。在飞书开放平台应用后台 → 添加应用能力 → 搜索 "Doc" 或 "DocX"，添加：

- `docx:document`（创建和编辑文档）
- `docx:document:readonly`（读取文档内容）

开通后发送 `/restart` 重新加载配置。

发送飞书文档链接无反应，检查链接格式是否为 `https://xxx.feishu.cn/docx/xxx`，其他格式暂不支持。也可确认 `/health` 输出中各项状态正常。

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
