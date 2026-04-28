---
name: project-search
description: "Search the local repository before answering Feishu or Claude Code requests about code, configuration, logs, errors, implementation locations, task markers, or phrases like 在哪, 哪里处理, 查项目, grep, rg. Use fast local search first, inspect relevant files, and answer with file paths and line numbers."
---

# Project Search

## Purpose

Search the local workspace before answering questions about how this bridge works, where behavior is implemented, what changed, or how to fix a project issue.

## Workflow

1. Identify the likely surface: bridge runtime, Feishu API calls, card rendering, Claude invocation, conversation memory, environment, or project skills.
2. List or search files:
   - Prefer `rg --files` and `rg -n "pattern"`.
   - On Windows, if `rg.exe` is blocked or unavailable, use `Get-ChildItem -Recurse` and `Select-String`.
3. Read only relevant files or line windows.
4. Answer with exact absolute file paths and line numbers when possible.
5. If the user asks for a fix, edit narrowly and run the smallest useful verification, such as `python -m py_compile feishu_bridge.py`.

## Local Priorities

- `feishu_bridge.py`: message handling, card output, Claude invocation, memory, Feishu REST calls.
- `.env.example`: documented environment variables. Never reveal values from `.env`.
- `.claude/skills/`: project-scoped skill behavior.
- `.conversation_memory.json`: inspect only when the user asks about conversation memory; redact private content in summaries.
- Generated reports under `.bridge-reports/`: use for previous search/report outputs.

## Guardrails

- Do not use web search for local implementation questions unless the user asks for external references.
- Do not print secrets, raw tokens, or full `.env` contents.
- Do not modify unrelated files or generated caches.
- Treat a dirty or non-git workspace as normal; do not revert user changes.

## Feishu Output

Keep answers practical:

- Start with the location or diagnosis.
- Include the key file references.
- Summarize only the relevant code path.
- If a change was made, say what was changed and what verification ran.
