# Security Policy

`feishu-codex-claude-bridge` is designed to run on your own machine and to let AI agents operate local projects through Feishu. Treat it as a remote-control surface for your computer.

## Supported Status

This project is currently alpha software. Security behavior may change quickly, and you should review configuration before exposing it to any team or public environment.

## Secrets

Never commit or share:

- `.env`
- `.env.*` except `.env.example`
- `.conversation_memory.json`
- `.bridge-memory/`
- `.bridge-reports/`
- Feishu app secrets
- DeepSeek, OpenAI, Anthropic, or other model provider API keys
- Codex or Claude Code session/auth tokens

The repository `.gitignore` excludes these local files by default. Check `git status --ignored` before publishing if you are unsure.

Feishu file attachments are downloaded under `.bridge-reports/attachments/` when attachment reading is enabled. Treat this directory as private runtime data because it may contain user-uploaded documents.

## Recommended Local Configuration

Use the smallest practical allowlist:

```dotenv
BRIDGE_ALLOWED_DIRS=D:\your\project\path;D:\feishu-codex-claude-bridge
```

Avoid broad paths such as:

```dotenv
BRIDGE_ALLOWED_DIRS=C:\
BRIDGE_ALLOWED_DIRS=C:\Users\YourName
```

The bridge injects the allowlist into Claude Code and Codex prompts, and passes it to Claude Code through `--add-dir` by default. This is still a safety layer, not a hard operating-system sandbox.

For private trusted machines, users may set `CLAUDE_PERMISSION_MODE=bypassPermissions` so Feishu tasks do not get stuck waiting for a desktop approval click. Do not enable this on shared machines, team bots with broad membership, or broad allowlists.

## Remote Editing Risks

This bridge can ask agents to read, edit, create, and delete files inside allowed directories. Before using it on important projects:

- Keep projects under git.
- Use `/diff` after significant tasks.
- Use `/rollback` only when you understand what will be reverted.
- Keep `.env`, credentials, production keys, and private data outside allowed directories where possible.
- Do not run the bridge on a shared computer unless you control the Feishu bot permissions.

## Network Exposure

The bridge uses Feishu/Lark WebSocket long connection mode and does not require a public inbound URL. Do not add your own public HTTP endpoint unless you also add authentication and request validation.

## Reporting Security Issues

If you publish a fork or public repository, enable GitHub private vulnerability reporting or provide a private contact method in this file before accepting outside users.

For personal use, rotate any exposed credentials immediately, delete leaked logs/memory files, and re-check git history before pushing again.
