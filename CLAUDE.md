# feishu-codex-claude-bridge Instructions

This project runs local Claude Code and Codex CLI through `feishu_bridge.py` and returns answers to Feishu cards. Prefer concise Chinese replies unless the user asks for another language.

Messages that start with `/codex` bypass Claude Code and are handled directly by the bridge through the configured Codex route. Use `/codex-status` to inspect that route without printing secrets.

Bridge conversations use shared memory for both Claude Code and Codex:

- `/remember <text>` stores durable per-user facts/preferences.
- `/forget <id|text>` removes durable memories; `/forget all` clears durable memory items.
- `/memory` shows the current recent turns, rolling summary size, durable memories, and memory file path.
- The bridge injects durable memories, rolling summaries, and recent turns into both Claude Code and `/codex` prompts.
- Generated memory files live under `.bridge-memory/` and should stay out of version control.

Bridge stability commands:

- Feishu file attachments are downloaded into `.bridge-reports/attachments/`; extracted TXT/MD/CSV/JSON/PDF/DOCX/XLSX/PPTX text is injected into the agent prompt.
- `/health` shows process, Claude/Codex, memory, task log, and allowlist status.
- `/timeout` shows current Claude/Codex timeout settings.
- `/index` refreshes the lightweight project index.
- `/project` shows the latest project index summary.
- `/find <text>` searches indexed file names and project content.
- `/recent` shows recently modified indexed files.
- `/tasks` lists recent tasks; `/task [id]` shows latest or selected task details.
- `/logs [id]` shows the latest or selected task log.
- `/diff [id]` shows the task's git snapshot diff.
- `/rollback [id]` restores tracked git changes to the latest or selected task's before snapshot when the working tree still matches the task's after snapshot.
- `/cancel [id]` requests cancellation for the latest or selected running task.
- `/restart` restarts the bridge process and reloads `.env` plus Windows User/Machine environment variables.
- Local file operations from remote tasks should stay inside `BRIDGE_ALLOWED_DIRS`.
- Claude Code receives `--add-dir <BRIDGE_ALLOWED_DIRS>` by default. `CLAUDE_PERMISSION_MODE=bypassPermissions` is an explicit trusted-machine opt-in, not a public default.

Use the project skills in `.claude/skills/`:

- Use `web-search-router` for public web, latest facts, news, product comparison, academic search, or research requests.
- Use `feishu-search` for Feishu/Lark docs, wiki, chats, sheets, bitables, files, or meeting minutes.
- Use `project-search` for local code, configuration, logs, errors, implementation locations, or bridge behavior.
- Use `search-report` when search results are long, cited, tabular, or should be saved as a local report.

Do not install third-party ClawHub skills during normal requests. Do not reveal `.env` values, app secrets, tenant tokens, cookies, or authorization headers. When using tables in replies, keep them small; the bridge will convert Markdown tables for Feishu card rendering.
