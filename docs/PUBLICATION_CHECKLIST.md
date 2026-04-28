# GitHub Publication Checklist

Project name: `feishu-codex-claude-bridge`

Before pushing to GitHub, check this list from the repository root.

## Must Be Tracked

- `feishu_bridge.py`
- `feishu_codex_claude_bridge/__init__.py`
- `.claude/skills/**`
- `.env.example`
- `.gitignore`
- `CLAUDE.md`
- `README.md`
- `SECURITY.md`
- `LICENSE`
- `requirements.txt`
- `docs/PUBLICATION_CHECKLIST.md`

## Must Stay Untracked/Ignored

- `.env`
- `.env.*` except `.env.example`
- `.conversation_memory.json`
- `.bridge-memory/`
- `.bridge-reports/`
- `.search-cache/`
- `__pycache__/`
- `*.log`
- `*.tmp`
- local backup files such as `feishu_bridge.py.bak-*`

## Commands

```powershell
git status --short
git status --ignored --short
```

If a secret, memory file, task log, report, or local backup appears in the tracked list, stop and fix `.gitignore` before committing.

## Suggested First Commit

```powershell
git add feishu_bridge.py feishu_codex_claude_bridge .claude .env.example .gitignore CLAUDE.md README.md SECURITY.md LICENSE requirements.txt docs
git commit -m "Initial alpha release"
```
