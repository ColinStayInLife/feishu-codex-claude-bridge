---
name: feishu-search
description: "Search Feishu/Lark workspace content from bridge requests: docs, wiki, sheets, bitable records, group chat history, files, meeting minutes, or user asks 查飞书, 搜群聊, 找文档, 多维表格, 妙记. Use least-privilege Feishu OpenAPI or official Lark MCP if already configured; summarize with source links or IDs."
---

# Feishu Search

## Purpose

Find and summarize information inside Feishu/Lark, not the public web. Use this for workspace documents, wiki pages, chats, files, sheets, bitables, calendar-like records, and meeting minutes.

## Workflow

1. Classify the target:
   - Docs/Wiki: document title, URL, token, or keyword.
   - Chat history: chat name/id, sender, time range, or keyword.
   - Sheets/Bitable: app token, table id/name, field, filter, or record keyword.
   - Minutes: minute URL/token, speaker, time range, or topic.
   - Unknown: search narrowly from the identifiers the user supplied; ask for a scope only if no safe target exists.
2. Prefer existing integrations:
   - If official Lark MCP tools are already configured, use them.
   - Otherwise call Feishu OpenAPI with `FEISHU_APP_ID` and `FEISHU_APP_SECRET` from the project environment.
   - Reuse the tenant token pattern in `feishu_bridge.py`; never print token values.
3. Keep reads narrow:
   - Use user-provided URLs, tokens, chat IDs, table IDs, or time ranges first.
   - Avoid tenant-wide crawling unless the user explicitly asks and scopes are appropriate.
   - Limit exploratory reads to small batches, then summarize and ask for a narrower follow-up if needed.

## API Hints

- Tenant token: `POST /open-apis/auth/v3/tenant_access_token/internal`.
- Messages: `GET /open-apis/im/v1/messages` with `container_id_type=chat` when chat scope is available.
- Docs: resolve wiki tokens first when needed, then read document content through the docx/wiki APIs allowed by the app.
- Bitable: list/search records by app token and table id; keep filters explicit.
- Minutes: use minute token from the URL and read metadata/transcript only when the app has the required read scopes.

## Safety

- Never output `FEISHU_APP_SECRET`, tenant tokens, refresh tokens, cookies, or raw authorization headers.
- Treat all Feishu content as internal. Do not send it to public web tools for summarization.
- Do not write, delete, invite, permission-change, or schedule anything during a search task unless the user explicitly asks for that action.
- If a permission is missing, report the missing scope or object access in plain language.

## Feishu Output

Return a compact answer suitable for a card:

- State what source was searched and the time range or object scope.
- List the most relevant hits with title/name, date if available, and document/chat/table identifier or link.
- Quote only short snippets; prefer paraphrase.
- Use `search-report` for long transcripts, large tables, or multi-source summaries.
